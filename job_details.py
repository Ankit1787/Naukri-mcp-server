import asyncio
import re
import argparse

from playwright.async_api import async_playwright


# ============================================================
# HELPERS
# ============================================================

def clean_text(text):
    if not text:
        return ""

    return re.sub(r"\s+", " ", text).strip()


def clean_experience(text):
    """
    Extract only experience information.
    Examples:
        3 - 6 years
        3-6 yrs
        5+ years
    """

    if not text:
        return ""

    text = clean_text(text)

    match = re.search(
        r"(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)\s*(?:years?|yrs?)",
        text,
        re.IGNORECASE,
    )

    if match:
        return f"{match.group(1)} - {match.group(2)} years"

    match = re.search(
        r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)",
        text,
        re.IGNORECASE,
    )

    if match:
        return f"{match.group(1)}+ years"

    return ""


def clean_salary(text):
    """
    Extract salary without accidentally returning experience.
    """

    if not text:
        return "Not Disclosed"

    text = clean_text(text)

    # Remove experience text accidentally captured by salary selector
    text = re.sub(
        r"\d+(?:\.\d+)?\s*[-–]\s*\d+(?:\.\d+)?\s*(?:years?|yrs?)",
        "",
        text,
        flags=re.IGNORECASE,
    )

    text = clean_text(text)

    if not text:
        return "Not Disclosed"

    # Common Naukri salary formats
    salary_match = re.search(
        r"\d+(?:\.\d+)?\s*[-–]\s*\d+(?:\.\d+)?\s*Lacs?\s*PA",
        text,
        re.IGNORECASE,
    )

    if salary_match:
        return clean_text(salary_match.group(0))

    salary_match = re.search(
        r"\d+(?:\.\d+)?\s*Lacs?\s*PA",
        text,
        re.IGNORECASE,
    )

    if salary_match:
        return clean_text(salary_match.group(0))

    if re.search(r"not disclosed", text, re.IGNORECASE):
        return "Not Disclosed"

    return text


def extract_experience_from_text(text):
    if not text:
        return ""

    match = re.search(
        r"(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)\s*(?:years?|yrs?)",
        text,
        re.IGNORECASE,
    )

    if match:
        return f"{match.group(1)} - {match.group(2)} years"

    match = re.search(
        r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)",
        text,
        re.IGNORECASE,
    )

    if match:
        return f"{match.group(1)}+ years"

    return ""


def extract_salary_from_text(text):
    if not text:
        return ""

    patterns = [
        r"\d+(?:\.\d+)?\s*[-–]\s*\d+(?:\.\d+)?\s*Lacs?\s*PA",
        r"\d+(?:\.\d+)?\s*Lacs?\s*PA",
        r"Not Disclosed",
    ]

    for pattern in patterns:
        match = re.search(
            pattern,
            text,
            re.IGNORECASE,
        )

        if match:
            return clean_text(match.group(0))

    return ""


# ============================================================
# SAFE SELECTOR HELPERS
# ============================================================

async def get_text_safe(page, selectors):
    """
    Try multiple selectors and return the first non-empty result.
    """

    for selector in selectors:

        try:

            locator = page.locator(selector)

            count = await locator.count()

            if count == 0:
                continue

            for i in range(min(count, 3)):

                try:

                    text = clean_text(
                        await locator.nth(i).inner_text()
                    )

                    if text:
                        return text

                except Exception:
                    continue

        except Exception:
            continue

    return ""


async def get_attribute_safe(
    page,
    selectors,
    attribute,
):
    for selector in selectors:

        try:

            locator = page.locator(selector)

            if await locator.count() == 0:
                continue

            value = await locator.first.get_attribute(
                attribute
            )

            if value:
                return clean_text(value)

        except Exception:
            continue

    return ""


# ============================================================
# JOB DETAILS EXTRACTION
# ============================================================

async def extract_job_details(page):
    """
    Extract detailed information from Naukri job page.
    Uses multiple selectors and fallbacks.
    """

    # ========================================================
    # TITLE
    # ========================================================

    title = await get_text_safe(
        page,
        [
            "h1.styles_jd-job-title__0K8Bz",
            "h1[class*='jd-job-title']",
            "h1[class*='job-title']",
            "h1",
        ],
    )

    # ========================================================
    # COMPANY
    # ========================================================

    company = await get_text_safe(
        page,
        [
            "div.styles_jd-header-comp-name__MvqAI a",
            "div[class*='jd-header-comp-name'] a",
            "a[class*='jd-header-comp-name']",
            "a[class*='comp-name']",
            "a[href*='/company/']",
        ],
    )

    # ========================================================
    # LOCATION
    # ========================================================

    location = await get_text_safe(
        page,
        [
            "span.styles_jd-job-location__0A1TE",
            "span[class*='jd-job-location']",
            "div[class*='jd-job-location']",
            "span[class*='location']",
            "div[class*='location']",
        ],
    )

    # ========================================================
    # EXPERIENCE
    # ========================================================

    experience_raw = await get_text_safe(
        page,
        [
            "span[class*='experience']",
            "div[class*='experience']",
            "li[class*='experience']",
            "span[class*='exp']",
            "div[class*='exp']",
        ],
    )

    experience = clean_experience(
        experience_raw
    )

    # ========================================================
    # SALARY
    # ========================================================

    salary_raw = await get_text_safe(
        page,
        [
            "span[class*='salary']",
            "div[class*='salary']",
            "li[class*='salary']",
            "span[class*='sal']",
            "div[class*='sal']",
        ],
    )

    salary = clean_salary(
        salary_raw
    )

    # ========================================================
    # HEADER FALLBACK
    # ========================================================

    if not location or not experience:

        try:

            info_selectors = [
                "div[class*='jd-job-header']",
                "div[class*='jd-header']",
                "section[class*='job-header']",
            ]

            header_text = ""

            for selector in info_selectors:

                try:

                    locator = page.locator(selector)

                    if await locator.count():

                        header_text = clean_text(
                            await locator.first.inner_text()
                        )

                        if header_text:
                            break

                except Exception:
                    continue

            if header_text:

                # --------------------------------------------
                # EXPERIENCE FALLBACK
                # --------------------------------------------

                if not experience:

                    experience = (
                        extract_experience_from_text(
                            header_text
                        )
                    )

                # --------------------------------------------
                # SALARY FALLBACK
                # --------------------------------------------

                if salary == "Not Disclosed":

                    extracted_salary = (
                        extract_salary_from_text(
                            header_text
                        )
                    )

                    if extracted_salary:
                        salary = clean_salary(
                            extracted_salary
                        )

                # --------------------------------------------
                # LOCATION FALLBACK
                # --------------------------------------------

                if not location:

                    location_patterns = [

                        r"(Pune)",
                        r"(Mumbai)",
                        r"(Bangalore)",
                        r"(Bengaluru)",
                        r"(Hyderabad)",
                        r"(Delhi)",
                        r"(Gurgaon)",
                        r"(Gurugram)",
                        r"(Noida)",
                        r"(Chennai)",
                        r"(Ahmedabad)",
                        r"(Indore)",
                    ]

                    for pattern in location_patterns:

                        match = re.search(
                            pattern,
                            header_text,
                            re.IGNORECASE,
                        )

                        if match:

                            location = clean_text(
                                match.group(1)
                            )

                            break

        except Exception:
            pass

    # ========================================================
    # BODY FALLBACK FOR EXPERIENCE
    # ========================================================

    if not experience:

        try:

            body_text = clean_text(
                await page.locator("body").inner_text()
            )

            experience = (
                extract_experience_from_text(
                    body_text
                )
            )

        except Exception:
            pass

    # ========================================================
    # BODY FALLBACK FOR SALARY
    # ========================================================

    if salary == "Not Disclosed":

        try:

            body_text = clean_text(
                await page.locator("body").inner_text()
            )

            extracted_salary = (
                extract_salary_from_text(
                    body_text
                )
            )

            if extracted_salary:
                salary = clean_salary(
                    extracted_salary
                )

        except Exception:
            pass

    # ========================================================
    # SKILLS
    # ========================================================

    skills = await get_text_safe(
        page,
        [
            "div.styles_key-skill__GIPn_",
            "div[class*='key-skill']",
            "section[class*='key-skill']",
            "div[class*='skills']",
        ],
    )

    # ========================================================
    # DESCRIPTION
    # ========================================================

    description = await get_text_safe(
        page,
        [
            "div.styles_JDC__dang-inner-html__h0K4t",
            "div[class*='dang-inner-html']",
            "div[class*='job-desc']",
            "section[class*='job-desc']",
        ],
    )

    # ========================================================
    # URL
    # ========================================================

    url = page.url

    # ========================================================
    # RETURN
    # ========================================================

    return {
        "success": True,
        "url": url,
        "title": title,
        "company": company,
        "location": location,
        "experience": experience,
        "salary": salary,
        "skills": skills,
        "description": description,
    }


# ============================================================
# MAIN
# ============================================================

async def main():

    parser = argparse.ArgumentParser(
        description="Extract Naukri job details"
    )

    parser.add_argument(
        "--url",
        help="Naukri job URL",
    )

    args = parser.parse_args()

    job_url = args.url

    # ========================================================
    # INTERACTIVE MODE
    # ========================================================

    if not job_url:

        job_url = input(
            "Enter Naukri job URL: "
        ).strip()

    # ========================================================
    # REMOVE MARKDOWN LINK FORMAT
    # ========================================================

    if job_url.startswith("[") and "](" in job_url:

        match = re.search(
            r"\]\((https?://[^)]+)\)",
            job_url,
        )

        if match:
            job_url = match.group(1)

    # ========================================================
    # VALIDATE URL
    # ========================================================

    if not job_url.startswith("http"):

        print(
            "ERROR: Please enter a valid Naukri job URL."
        )

        return

    # ========================================================
    # PLAYWRIGHT
    # ========================================================

    async with async_playwright() as p:

        browser = await p.chromium.launch(
            headless=False
        )

        page = await browser.new_page(
            viewport={
                "width": 1440,
                "height": 900,
            }
        )

        print(
            f"\nOpening: {job_url}\n"
        )

        try:

            # =================================================
            # OPEN PAGE
            # =================================================

            await page.goto(
                job_url,
                wait_until="domcontentloaded",
                timeout=60000,
            )

            await page.wait_for_timeout(
                5000
            )

            # =================================================
            # EXTRACT
            # =================================================

            result = await extract_job_details(
                page
            )

            # =================================================
            # DISPLAY
            # =================================================

            print("=" * 80)
            print("JOB DETAILS")
            print("=" * 80)

            print(
                f"\nSUCCESS:"
            )

            print(
                result["success"]
            )

            print(
                f"\nURL:"
            )

            print(
                result["url"]
            )

            print(
                f"\nTITLE:"
            )

            print(
                result["title"]
            )

            print(
                f"\nCOMPANY:"
            )

            print(
                result["company"]
            )

            print(
                f"\nLOCATION:"
            )

            print(
                result["location"]
            )

            print(
                f"\nEXPERIENCE:"
            )

            print(
                result["experience"]
            )

            print(
                f"\nSALARY:"
            )

            print(
                result["salary"]
            )

            print(
                f"\nSKILLS:"
            )

            print(
                result["skills"]
            )

            print(
                f"\nDESCRIPTION:"
            )

            print(
                result["description"]
            )

            print(
                "\n" + "=" * 80
            )

        except Exception as e:

            print(
                "\nFAILED:"
            )

            print(
                str(e)
            )

        finally:

            await browser.close()


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    asyncio.run(main())