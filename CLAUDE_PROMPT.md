# Claude Daily Job Search Prompt

Scraping is already completed via terminal.

Please do these steps without asking for confirmation:

1. Call `process_jobs` and wait for completion.
2. Call `get_job_statistics`.
3. Call `export_new_jobs_to_excel` with `limit=100`.
4. Call `get_new_jobs` with `limit=100`.
5. Show ALL new jobs.

Use this format:

## Daily Job Search Summary

- **Total Jobs in Database:** [number]
- **Already Seen Previously:** [number]
- **Already Applied:** [number]
- **NEW Jobs Today:** [number]
- **Excel File Location:** [full file path]

---

## New Jobs to Apply Today

### 1. [Job Title]

- **Company:** [company]
- **Location:** [location]
- **Experience:** [experience]
- **Salary:** [salary or "Not disclosed"]
- **Posted:** [posted]
- **Work Mode:** [work_mode]
- **Match Score:** [score]
- **Priority:** [priority]
- **Direct Apply Link:** [url]

Continue for ALL new jobs.

Do NOT stop between steps.

If there are no new jobs, say:

"No new jobs today."