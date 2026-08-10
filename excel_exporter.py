import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter

INPUT_FILE = Path("naukri/processed_jobs.json")
OUTPUT_FILE = Path("naukri/naukri_jobs.xlsx")

def autosize(ws):
    for column_cells in ws.columns:
        max_length = 0
        column = column_cells[0].column
        for cell in column_cells:
            value = str(cell.value or "")
            max_length = max(max_length, len(value))
        ws.column_dimensions[get_column_letter(column)].width = min(max(max_length + 2, 12), 45)

def add_header(ws, headers):
    for col, header in enumerate(headers, 1):
        cell = ws.cell(1, col, header)
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"{INPUT_FILE} not found. Run job_processor.py first."
        )

    jobs = json.loads(INPUT_FILE.read_text(encoding="utf-8"))

    wb = Workbook()

    # ---------------------------------------------------------
    # Sheet 1: Top Matches
    # ---------------------------------------------------------
    ws = wb.active
    ws.title = "Top Matches"

    headers = [
        "Rank", "Match Score", "Priority", "Title", "Company",
        "Location", "Experience", "Salary", "Posted", "Work Mode",
        "Matched Skills", "Missing Skills", "URL", "Application Status"
    ]
    add_header(ws, headers)

    for rank, job in enumerate(jobs[:50], 1):
        ws.append([
            rank,
            job.get("match_score"),
            job.get("priority"),
            job.get("title"),
            job.get("company"),
            job.get("location"),
            job.get("experience"),
            job.get("salary"),
            job.get("posted"),
            job.get("work_mode"),
            ", ".join(job.get("matched_skills", [])),
            ", ".join(job.get("missing_skills", [])),
            job.get("url"),
            job.get("application_status", "Not Applied"),
        ])

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    autosize(ws)

    # ---------------------------------------------------------
    # Sheet 2: All Jobs
    # ---------------------------------------------------------
    ws2 = wb.create_sheet("All Jobs")

    headers2 = [
        "Match Score", "Priority", "Title", "Company", "Location",
        "Experience", "Salary", "Posted", "Work Mode",
        "Extracted Skills", "Matched Skills", "Missing Skills",
        "URL", "Search Role", "Search Location", "Application Status"
    ]
    add_header(ws2, headers2)

    for job in jobs:
        ws2.append([
            job.get("match_score"),
            job.get("priority"),
            job.get("title"),
            job.get("company"),
            job.get("location"),
            job.get("experience"),
            job.get("salary"),
            job.get("posted"),
            job.get("work_mode"),
            ", ".join(job.get("extracted_skills", [])),
            ", ".join(job.get("matched_skills", [])),
            ", ".join(job.get("missing_skills", [])),
            job.get("url"),
            job.get("search_role"),
            job.get("search_location"),
            job.get("application_status", "Not Applied"),
        ])

    ws2.freeze_panes = "A2"
    ws2.auto_filter.ref = ws2.dimensions
    autosize(ws2)

    # ---------------------------------------------------------
    # Sheet 3: Application Tracker
    # ---------------------------------------------------------
    ws3 = wb.create_sheet("Application Tracker")

    tracker_headers = [
        "Company", "Job Title", "Location", "Match Score",
        "Priority", "URL", "Applied", "Application Date",
        "Status", "Interview", "Notes"
    ]
    add_header(ws3, tracker_headers)

    for job in jobs:
        ws3.append([
            job.get("company"),
            job.get("title"),
            job.get("location"),
            job.get("match_score"),
            job.get("priority"),
            job.get("url"),
            "No",
            "",
            "Not Applied",
            "",
            "",
        ])

    ws3.freeze_panes = "A2"
    ws3.auto_filter.ref = ws3.dimensions
    autosize(ws3)

    OUTPUT_FILE.parent.mkdir(exist_ok=True)
    wb.save(OUTPUT_FILE)

    print("=" * 70)
    print("EXCEL EXPORT COMPLETE")
    print("=" * 70)
    print(f"Jobs exported : {len(jobs)}")
    print(f"Excel file    : {OUTPUT_FILE.resolve()}")
    print("=" * 70)

if __name__ == "__main__":
    main()
