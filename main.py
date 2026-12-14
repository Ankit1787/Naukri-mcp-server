from fastmcp import FastMCP
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import subprocess
import sys
import json
import re
import time
import tempfile
import shutil
import os
from datetime import datetime

# ============================================================
# FIX WORKING DIRECTORY
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
os.chdir(BASE_DIR)

# ============================================================
# PYTHON EXECUTABLE
# ============================================================

VENV_PYTHON = BASE_DIR / ".venv" / "Scripts" / "python.exe"
PYTHON = str(VENV_PYTHON) if VENV_PYTHON.exists() else sys.executable

mcp = FastMCP(
    name="Naukri Job Assistant",
    version="10.0.0",
)

NAUKRI_DIR = BASE_DIR / "naukri"
NAUKRI_DIR.mkdir(exist_ok=True)

PROCESSED_FILE = NAUKRI_DIR / "processed_jobs.json"
EXCEL_FILE = NAUKRI_DIR / "naukri_latest_jobs.xlsx"

# Track shown and applied jobs
SEEN_JOBS_FILE = NAUKRI_DIR / "seen_jobs.json"

STATUSES = {
    "Not Applied",
    "Applied",
    "Interview",
    "Selected",
    "Rejected",
    "On Hold",
}

MAX_WORKERS = 2
SCRAPER_TIMEOUT = 180  # 3 minutes per search


# ============================================================
# URL
# ============================================================

def clean_url(value):
    value = str(value or "").strip()

    match = re.search(
        r"\]\((https?://[^)]+)\)",
        value,
    )

    if match:
        return match.group(1)

    return value.strip('"').strip("'")


# ============================================================
# JOB STORAGE
# ============================================================

def load_jobs():
    if not PROCESSED_FILE.exists():
        return []

    try:
        data = json.loads(
            PROCESSED_FILE.read_text(
                encoding="utf-8"
            )
        )

        return data if isinstance(data, list) else []

    except Exception:
        return []


def save_jobs(jobs):
    PROCESSED_FILE.write_text(
        json.dumps(
            jobs,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


# ============================================================
# SEEN JOBS TRACKING
# ============================================================

def load_seen_urls():
    """Load the set of URLs that have been shown to user before."""
    if not SEEN_JOBS_FILE.exists():
        return set()

    try:
        seen_data = json.loads(
            SEEN_JOBS_FILE.read_text(encoding="utf-8")
        )
        return set(seen_data.get("shown_urls", []))
    except Exception:
        return set()


def save_seen_urls(seen_urls):
    """Save the set of shown URLs to file."""
    SEEN_JOBS_FILE.write_text(
        json.dumps(
            {
                "shown_urls": sorted(seen_urls),
                "last_updated": datetime.now().isoformat(
                    timespec="seconds"
                ),
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


# ============================================================
# PROCESS JOBS FROM CSV
# ============================================================

@mcp.tool()
def process_jobs():
    """
    Process scraped CSV file and generate processed_jobs.json.
    Reads from naukri/naukri_filtered_jobs.csv
    """

    input_file = NAUKRI_DIR / "naukri_filtered_jobs.csv"

    if not input_file.exists():
        return {
            "success": False,
            "error": (
                f"Input file not found: {input_file}\n"
                "Run scraper.py first."
            )
        }

    try:

        import importlib.util
        import io
        import contextlib

        spec = importlib.util.spec_from_file_location(
            "job_processor",
            BASE_DIR / "job_processor.py"
        )

        job_processor = importlib.util.module_from_spec(spec)

        with contextlib.redirect_stdout(io.StringIO()), \
             contextlib.redirect_stderr(io.StringIO()):

            spec.loader.exec_module(job_processor)
            job_processor.main()

        # Verify output
        if not PROCESSED_FILE.exists():
            return {
                "success": False,
                "error": "Processing completed but output file not found."
            }

        jobs = load_jobs()

        return {
            "success": True,
            "message": "Jobs processed successfully.",
            "processed_count": len(jobs),
            "output_file": str(PROCESSED_FILE),
        }

    except Exception as exc:
        return {
            "success": False,
            "error": str(exc),
        }


# ============================================================
# PARSE SCRAPER OUTPUT
# ============================================================

def parse_scraper_output(output, role, location):

    jobs = []

    for line in output.splitlines():

        if not line.startswith("JOB|"):
            continue

        parts = line.split("|")

        if len(parts) < 8:
            continue

        title = parts[1].strip()
        company = parts[2].strip()
        job_location = parts[3].strip()
        experience = parts[4].strip()
        salary = parts[5].strip()
        posted = parts[6].strip()
        url = "|".join(parts[7:]).strip()
        url = clean_url(url)

        if not title or not url:
            continue

        jobs.append({
            "title": title,
            "company": company,
            "location": job_location,
            "experience": experience,
            "salary": salary,
            "posted": posted,
            "work_mode": detect_work_mode(job_location),
            "url": url,
            "search_role": role,
            "search_location": location,
        })

    return jobs


def detect_work_mode(location):
    text = str(location or "").lower()

    if "remote" in text:
        return "Remote"

    if "hybrid" in text:
        return "Hybrid"

    return "On-site / Unknown"


# ============================================================
# RUN ONE SEARCH
# ============================================================

def run_one_search(role, location, days, max_pages):

    temp_dir = Path(
        tempfile.mkdtemp(prefix="naukri_search_")
    )

    try:

        scraper_source = BASE_DIR / "scraper.py"
        scraper_copy = temp_dir / "scraper.py"
        shutil.copy2(scraper_source, scraper_copy)

        command = [
            PYTHON,
            str(scraper_copy),
            "--roles", role,
            "--locations", location,
            "--days", str(days),
            "--max-pages", str(max_pages),
        ]

        started = time.time()

        try:

            result = subprocess.run(
                command,
                cwd=str(temp_dir),
                capture_output=True,
                text=True,
                timeout=SCRAPER_TIMEOUT,
                encoding="utf-8",
                errors="replace",
            )

        except subprocess.TimeoutExpired:

            return {
                "success": False,
                "role": role,
                "location": location,
                "jobs": [],
                "error": f"Timeout after {SCRAPER_TIMEOUT}s",
                "elapsed": round(time.time() - started, 1),
            }

        output = result.stdout or ""
        error = result.stderr or ""

        jobs = parse_scraper_output(output, role, location)

        return {
            "success": result.returncode == 0,
            "role": role,
            "location": location,
            "jobs": jobs,
            "job_count": len(jobs),
            "error": error[-1000:],
            "elapsed": round(time.time() - started, 1),
        }

    except Exception as exc:

        return {
            "success": False,
            "role": role,
            "location": location,
            "jobs": [],
            "error": str(exc),
        }

    finally:

        shutil.rmtree(temp_dir, ignore_errors=True)


# ============================================================
# DEDUPLICATION
# ============================================================

def deduplicate_jobs(jobs):

    seen_urls = set()
    result = []

    for job in jobs:

        url = clean_url(job.get("url"))

        if not url:
            continue

        key = url.lower()

        if key in seen_urls:
            continue

        seen_urls.add(key)
        result.append(job)

    return result


# ============================================================
# APPLICATION HISTORY
# ============================================================

def merge_application_history(jobs):

    previous = {}

    for old_job in load_jobs():

        url = clean_url(old_job.get("url"))

        if url:
            previous[url.lower()] = old_job

    result = []

    for job in jobs:

        url = clean_url(job.get("url"))

        if not url:
            continue

        old = previous.get(url.lower(), {})

        job["url"] = url
        job["application_status"] = old.get("application_status", "Not Applied")
        job["priority"] = old.get("priority", "MEDIUM")
        job["match_score"] = old.get("match_score", 0)
        job["discovered_at"] = old.get(
            "discovered_at",
            datetime.now().isoformat(timespec="seconds"),
        )

        result.append(job)

    return result


# ============================================================
# EXCEL EXPORT FUNCTION
# ============================================================

def run_excel_export(jobs, filename=None):

    try:

        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Latest Jobs"

        columns = [
            "title",
            "company",
            "location",
            "experience",
            "salary",
            "posted",
            "work_mode",
            "search_role",
            "search_location",
            "match_score",
            "priority",
            "application_status",
            "url",
        ]

        headers = [
            "Job Title",
            "Company",
            "Location",
            "Experience",
            "Salary",
            "Posted",
            "Work Mode",
            "Search Role",
            "Search Location",
            "Match Score",
            "Priority",
            "Application Status",
            "Direct Naukri URL",
        ]

        sheet.append(headers)

        for cell in sheet[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(vertical="center")

        for job in jobs:
            sheet.append([
                job.get(column, "")
                for column in columns
            ])

        for cell in sheet["M"][1:]:
            if cell.value:
                cell.hyperlink = cell.value
                cell.style = "Hyperlink"

        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions

        widths = {
            "A": 38, "B": 28, "C": 32,
            "D": 16, "E": 16, "F": 18,
            "G": 18, "H": 24, "I": 20,
            "J": 12, "K": 12, "L": 18,
            "M": 85,
        }

        for column, width in widths.items():
            sheet.column_dimensions[column].width = width

        # Use custom filename or default
        output_file = filename if filename else EXCEL_FILE

        workbook.save(output_file)

        return {
            "success": True,
            "path": str(Path(output_file).resolve()),
            "count": len(jobs),
        }

    except Exception as exc:

        return {
            "success": False,
            "error": str(exc),
        }


# ============================================================
# DAILY SEARCH
# ============================================================

@mcp.tool()
def daily_job_search(
    roles: list[str],
    locations: list[str],
    posted_within_days: int = 3,
    max_pages: int = 1,
    top_jobs: int = 50,
    should_export_excel: bool = True,
):
    """
    Search latest Naukri jobs.

    Each role/location combination runs independently.
    """

    if not roles:
        return {"success": False, "error": "roles cannot be empty."}

    if not locations:
        return {"success": False, "error": "locations cannot be empty."}

    roles = list(dict.fromkeys(
        str(role).strip() for role in roles if str(role).strip()
    ))

    locations = list(dict.fromkeys(
        str(location).strip() for location in locations if str(location).strip()
    ))

    roles = roles[:4]
    locations = locations[:4]

    days = max(1, min(int(posted_within_days), 7))
    pages = max(1, min(int(max_pages), 10))
    limit = max(1, min(int(top_jobs), 100))

    combinations = [
        (role, location)
        for role in roles
        for location in locations
    ]

    started = time.time()

    all_jobs = []
    successful = 0
    failed = 0
    failures = []

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:

        futures = {
            executor.submit(
                run_one_search,
                role,
                location,
                days,
                pages,
            ): (role, location)
            for role, location in combinations
        }

        for future in as_completed(futures):

            role, location = futures[future]

            try:
                result = future.result()
            except Exception as exc:
                failed += 1
                failures.append({
                    "role": role,
                    "location": location,
                    "error": str(exc),
                })
                continue

            if result.get("success"):
                successful += 1
            else:
                failed += 1
                failures.append({
                    "role": role,
                    "location": location,
                    "error": result.get("error", "Unknown error"),
                })

            all_jobs.extend(result.get("jobs", []))

    unique_jobs = deduplicate_jobs(all_jobs)
    unique_jobs = merge_application_history(unique_jobs)
    save_jobs(unique_jobs)

    selected_jobs = unique_jobs[:limit]

    excel_result = None

    if should_export_excel:
        excel_result = run_excel_export(selected_jobs)

    elapsed = round(time.time() - started, 1)

    return {
        "success": True,
        "message": "Naukri latest-job search completed.",
        "elapsed_seconds": elapsed,
        "search": {
            "roles": roles,
            "locations": locations,
            "posted_within_days": days,
            "max_pages": pages,
            "total_combinations": len(combinations),
            "successful_searches": successful,
            "failed_searches": failed,
        },
        "total_jobs_found": len(all_jobs),
        "unique_jobs": len(unique_jobs),
        "returned_jobs": len(selected_jobs),
        "jobs": selected_jobs,
        "direct_application_links": [
            clean_url(job.get("url"))
            for job in selected_jobs
            if clean_url(job.get("url"))
        ],
        "excel": excel_result,
        "excel_file": (
            excel_result.get("path")
            if excel_result and excel_result.get("success")
            else None
        ),
        "failures": failures,
    }


# ============================================================
# SINGLE SEARCH
# ============================================================

@mcp.tool()
def search_naukri_jobs(
    role: str,
    location: str,
    posted_within_days: int = 3,
    max_pages: int = 1,
):
    """
    Search one role and one location on Naukri.
    """

    if not role or not location:
        return {
            "success": False,
            "error": "role and location are required.",
        }

    result = run_one_search(
        role,
        location,
        max(1, min(posted_within_days, 7)),
        max(1, min(int(max_pages), 10)),
    )

    return {
        "success": result.get("success"),
        "role": role,
        "location": location,
        "count": len(result.get("jobs", [])),
        "jobs": result.get("jobs", []),
        "error": result.get("error", ""),
    }


# ============================================================
# TOP JOBS
# ============================================================

@mcp.tool()
def get_top_jobs(limit: int = 20):
    """
    Return top jobs from processed_jobs.json
    """

    jobs = load_jobs()
    limit = max(1, min(int(limit), 100))
    jobs = jobs[:limit]

    return {
        "success": True,
        "count": len(jobs),
        "jobs": jobs,
    }


# ============================================================
# GET NEW JOBS (excludes already shown/applied)
# ============================================================

@mcp.tool()
def get_new_jobs(limit: int = 100):
    """
    Get only NEW jobs that haven't been shown before
    and haven't been applied to.
    
    Automatically marks returned jobs as "seen" so they
    won't appear next time.
    """

    all_jobs = load_jobs()

    if not all_jobs:
        return {
            "success": False,
            "error": "No jobs available. Run scraper first."
        }

    seen_urls = load_seen_urls()

    # Filter out already seen jobs and already applied jobs
    new_jobs = []
    for job in all_jobs:
        url = clean_url(job.get("url", "")).lower()

        if not url:
            continue

        if url in seen_urls:
            continue

        status = job.get("application_status", "Not Applied")
        if status != "Not Applied":
            continue

        new_jobs.append(job)

    limit = max(1, min(int(limit), 100))
    selected_jobs = new_jobs[:limit]

    # Mark these jobs as seen
    already_seen_count = len(seen_urls)
    for job in selected_jobs:
        url = clean_url(job.get("url", "")).lower()
        if url:
            seen_urls.add(url)

    save_seen_urls(seen_urls)

    # Count already applied jobs
    applied_count = sum(
        1 for job in all_jobs
        if job.get("application_status", "Not Applied") != "Not Applied"
    )

    return {
        "success": True,
        "count": len(selected_jobs),
        "total_in_database": len(all_jobs),
        "already_seen_previously": already_seen_count,
        "already_applied": applied_count,
        "new_jobs_shown": len(selected_jobs),
        "jobs": selected_jobs,
    }


# ============================================================
# EXPORT NEW JOBS TO EXCEL
# ============================================================

@mcp.tool()
def export_new_jobs_to_excel(limit: int = 100):
    """
    Export ONLY new unseen jobs to Excel.
    Excludes already shown and applied jobs.
    Creates a timestamped file to avoid overwriting.
    """

    all_jobs = load_jobs()

    if not all_jobs:
        return {
            "success": False,
            "error": "No jobs available. Run scraper first."
        }

    seen_urls = load_seen_urls()

    new_jobs = []
    for job in all_jobs:
        url = clean_url(job.get("url", "")).lower()

        if not url or url in seen_urls:
            continue

        status = job.get("application_status", "Not Applied")
        if status != "Not Applied":
            continue

        new_jobs.append(job)

    limit = max(1, min(int(limit), 100))
    selected_jobs = new_jobs[:limit]

    if not selected_jobs:
        return {
            "success": False,
            "error": (
                "No new jobs to export. "
                "All available jobs already shown or applied. "
                "Run scraper again to fetch fresh jobs."
            )
        }

    # Mark jobs as seen
    for job in selected_jobs:
        url = clean_url(job.get("url", "")).lower()
        if url:
            seen_urls.add(url)

    save_seen_urls(seen_urls)

    # Create timestamped filename so old files are preserved
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    daily_excel = NAUKRI_DIR / f"naukri_new_jobs_{timestamp}.xlsx"

    result = run_excel_export(selected_jobs, filename=daily_excel)

    return result


# ============================================================
# RESET SEEN JOBS
# ============================================================

@mcp.tool()
def reset_seen_jobs():
    """
    Clear the seen-jobs tracking.
    All jobs will appear as new again.
    Use this if you want to see all jobs from scratch.
    """
    if SEEN_JOBS_FILE.exists():
        SEEN_JOBS_FILE.unlink()

    return {
        "success": True,
        "message": (
            "Seen jobs history cleared. "
            "All jobs will be shown as new again."
        )
    }


# ============================================================
# EXPORT ALL JOBS
# ============================================================

@mcp.tool()
def export_jobs_to_excel():
    """
    Export ALL saved jobs to Excel file (not filtered).
    """

    jobs = load_jobs()

    if not jobs:
        return {
            "success": False,
            "error": "No jobs available for Excel export.",
        }

    return run_excel_export(jobs)


# ============================================================
# APPLICATION STATUS
# ============================================================

@mcp.tool()
def update_application_status(
    url: str,
    status: str,
):
    """
    Update application status of a job.

    Valid statuses:
    - Not Applied
    - Applied
    - Interview
    - Selected
    - Rejected
    - On Hold
    """

    if status not in STATUSES:
        return {
            "success": False,
            "error": (
                f"Invalid status '{status}'. "
                f"Allowed: {sorted(STATUSES)}"
            ),
        }

    url = clean_url(url)
    jobs = load_jobs()

    for job in jobs:

        if clean_url(job.get("url")).lower() == url.lower():

            old_status = job.get("application_status", "Not Applied")
            job["application_status"] = status
            save_jobs(jobs)

            return {
                "success": True,
                "message": "Application status updated.",
                "job": {
                    "title": job.get("title"),
                    "company": job.get("company"),
                    "url": url,
                    "old_status": old_status,
                    "new_status": status,
                },
            }

    return {
        "success": False,
        "error": "Job URL not found.",
    }


# ============================================================
# APPLICATIONS
# ============================================================

@mcp.tool()
def get_applications(
    status: str = "",
    limit: int = 100,
):
    """
    Get jobs filtered by application status.
    """

    jobs = load_jobs()

    if status:

        if status not in STATUSES:
            return {
                "success": False,
                "error": f"Invalid status '{status}'.",
            }

        jobs = [
            job for job in jobs
            if job.get("application_status", "Not Applied") == status
        ]

    limit = max(1, min(int(limit), 100))
    jobs = jobs[:limit]

    return {
        "success": True,
        "status": status or "ALL",
        "count": len(jobs),
        "jobs": jobs,
    }


# ============================================================
# STATISTICS
# ============================================================

@mcp.tool()
def get_job_statistics():
    """
    Get job search and application statistics.
    """

    jobs = load_jobs()

    statistics = {status: 0 for status in STATUSES}

    for job in jobs:

        status = job.get("application_status", "Not Applied")

        if status in statistics:
            statistics[status] += 1

    # Also count seen jobs
    seen_urls = load_seen_urls()

    return {
        "success": True,
        "total_jobs": len(jobs),
        "already_shown": len(seen_urls),
        "application_status": statistics,
    }


# ============================================================
# PROFILE
# ============================================================

@mcp.resource("naukri://profile")
def get_profile():

    try:
        from config import PROFILE
        return PROFILE
    except Exception as exc:
        return {"error": str(exc)}


# ============================================================
# PREFERENCES
# ============================================================

@mcp.resource("naukri://preferences")
def get_job_preferences():

    try:

        from config import (
            TARGET_ROLES,
            PREFERRED_LOCATIONS,
            EXCLUDE_ROLES,
            MIN_SALARY,
        )

        return {
            "target_roles": TARGET_ROLES,
            "preferred_locations": PREFERRED_LOCATIONS,
            "exclude_roles": EXCLUDE_ROLES,
            "minimum_salary": MIN_SALARY,
        }

    except Exception as exc:
        return {"error": str(exc)}


# ============================================================
# START
# ============================================================

def run_server():
    """Run the MCP server over stdio, or HTTP when requested."""
    if "--http" in sys.argv:
        mcp.run(
            transport="http",
            host="0.0.0.0",
            port=8000,
        )
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    run_server()
