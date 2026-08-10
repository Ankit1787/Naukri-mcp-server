import json
from pathlib import Path


JOBS_FILE = Path("naukri/processed_jobs.json")


VALID_STATUSES = {
    "Not Applied",
    "Applied",
    "Interview",
    "Rejected",
    "Selected",
    "On Hold",
}


def load_jobs():
    """Load processed jobs from JSON."""

    if not JOBS_FILE.exists():
        raise FileNotFoundError(
            f"Jobs file not found: {JOBS_FILE.resolve()}"
        )

    with JOBS_FILE.open(
        "r",
        encoding="utf-8"
    ) as f:

        return json.load(f)


def save_jobs(jobs):
    """Save jobs back to JSON."""

    JOBS_FILE.write_text(
        json.dumps(
            jobs,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )


# ============================================================
# UPDATE APPLICATION STATUS
# ============================================================

def update_application_status(
    job_url: str,
    status: str
):
    """
    Update application status for a job.
    """

    status = status.strip().title()

    if status not in VALID_STATUSES:
        return {
            "success": False,
            "error": (
                f"Invalid status: {status}. "
                f"Allowed: {sorted(VALID_STATUSES)}"
            )
        }

    jobs = load_jobs()

    for job in jobs:

        if job.get("url") == job_url:

            old_status = job.get(
                "application_status",
                "Not Applied"
            )

            job["application_status"] = status

            save_jobs(jobs)

            return {
                "success": True,
                "message": "Application status updated",
                "title": job.get("title"),
                "company": job.get("company"),
                "old_status": old_status,
                "new_status": status,
                "url": job_url,
            }

    return {
        "success": False,
        "error": "Job not found",
        "url": job_url,
    }


# ============================================================
# GET JOBS BY APPLICATION STATUS
# ============================================================

def get_jobs_by_status(status: str):

    status = status.strip().title()

    if status not in VALID_STATUSES:
        return {
            "success": False,
            "error": (
                f"Invalid status: {status}. "
                f"Allowed: {sorted(VALID_STATUSES)}"
            )
        }

    jobs = load_jobs()

    results = [
        job
        for job in jobs
        if job.get(
            "application_status",
            "Not Applied"
        ) == status
    ]

    return {
        "success": True,
        "status": status,
        "count": len(results),
        "jobs": results,
    }


# ============================================================
# GET JOBS BY PRIORITY
# ============================================================

def get_jobs_by_priority(priority: str):

    priority = priority.strip().upper()

    if priority not in {
        "HIGH",
        "MEDIUM",
        "LOW"
    }:

        return {
            "success": False,
            "error": "Priority must be HIGH, MEDIUM or LOW"
        }

    jobs = load_jobs()

    results = [
        job
        for job in jobs
        if job.get("priority", "").upper()
        == priority
    ]

    results.sort(
        key=lambda x: x.get(
            "match_score",
            0
        ),
        reverse=True
    )

    return {
        "success": True,
        "priority": priority,
        "count": len(results),
        "jobs": results,
    }


# ============================================================
# GET JOBS BY SKILL
# ============================================================

def get_jobs_by_skill(skill: str):

    skill = skill.strip().lower()

    jobs = load_jobs()

    results = []

    for job in jobs:

        job_skills = [
            str(s).lower()
            for s in job.get(
                "extracted_skills",
                []
            )
        ]

        if skill in job_skills:

            results.append(job)

    results.sort(
        key=lambda x: x.get(
            "match_score",
            0
        ),
        reverse=True
    )

    return {
        "success": True,
        "skill": skill,
        "count": len(results),
        "jobs": results,
    }


# ============================================================
# GET JOBS BY COMPANY
# ============================================================

def get_jobs_by_company(company: str):

    company = company.strip().lower()

    jobs = load_jobs()

    results = [
        job
        for job in jobs
        if company in str(
            job.get("company", "")
        ).lower()
    ]

    results.sort(
        key=lambda x: x.get(
            "match_score",
            0
        ),
        reverse=True
    )

    return {
        "success": True,
        "company": company,
        "count": len(results),
        "jobs": results,
    }


# ============================================================
# JOB STATISTICS
# ============================================================

def get_job_statistics():

    jobs = load_jobs()

    status_counts = {
        status: 0
        for status in VALID_STATUSES
    }

    priority_counts = {
        "HIGH": 0,
        "MEDIUM": 0,
        "LOW": 0,
    }

    for job in jobs:

        status = job.get(
            "application_status",
            "Not Applied"
        )

        if status in status_counts:
            status_counts[status] += 1

        priority = job.get(
            "priority",
            ""
        ).upper()

        if priority in priority_counts:
            priority_counts[priority] += 1

    return {
        "success": True,
        "total_jobs": len(jobs),
        "application_status": status_counts,
        "priority": priority_counts,
    }

if __name__ == "__main__":

    print(get_job_statistics())