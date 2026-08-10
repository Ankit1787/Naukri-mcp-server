import asyncio
from playwright.async_api import async_playwright


async def main():

    async with async_playwright() as p:

        browser = await p.chromium.launch(
            headless=False
        )

        page = await browser.new_page(
            viewport={
                "width": 1440,
                "height": 900
            }
        )

        url = (
            "https://www.naukri.com/"
            "genai-engineer-jobs-in-pune"
            "?k=genai%20engineer&l=pune"
        )

        print("Opening:", url)

        await page.goto(
            url,
            wait_until="domcontentloaded",
            timeout=60000
        )

        await page.wait_for_timeout(5000)

        print("\nPage loaded:")
        print(page.url)

        # Find job cards
        cards = page.locator(
            "div.cust-job-tuple"
        )

        count = await cards.count()

        print("\nJob cards found:", count)

        for i in range(min(count, 10)):

            card = cards.nth(i)

            print("\n" + "=" * 60)
            print(f"JOB {i + 1}")
            print("=" * 60)

            # Job title
            title = card.locator(
                "a.title"
            )

            if await title.count():
                print(
                    "Title:",
                    (await title.first.inner_text()).strip()
                )

            # Company
            company = card.locator(
                "a.comp-name"
            )

            if await company.count():
                print(
                    "Company:",
                    (await company.first.inner_text()).strip()
                )

            # Location
            location = card.locator(
                ".locWdth"
            )

            if await location.count():
                print(
                    "Location:",
                    (await location.first.inner_text()).strip()
                )

            # Experience
            experience = card.locator(
                ".expwdth"
            )

            if await experience.count():
                print(
                    "Experience:",
                    (await experience.first.inner_text()).strip()
                )

            # Salary
            salary = card.locator(
                ".sal"
            )

            if await salary.count():
                print(
                    "Salary:",
                    (await salary.first.inner_text()).strip()
                )

            # Posted date
            date = card.locator(
                ".job-post-day"
            )

            if await date.count():
                print(
                    "Posted:",
                    (await date.first.inner_text()).strip()
                )

            # Job URL
            link = card.locator(
                "a.title"
            )

            if await link.count():
                print(
                    "URL:",
                    await link.first.get_attribute("href")
                )

        print("\nFinished.")

        await page.wait_for_timeout(30000)

        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())