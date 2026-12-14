import asyncio
import unittest

import main
from scraper import matches_experience, parse_days, parse_experience_range


class ScraperHelperTests(unittest.TestCase):
    def test_parse_days(self):
        self.assertEqual(parse_days("Today"), 0)
        self.assertEqual(parse_days("2 days ago"), 2)
        self.assertEqual(parse_days("3 weeks ago"), 21)

    def test_parse_experience_range(self):
        self.assertEqual(parse_experience_range("3-6 Years"), (3.0, 6.0))
        self.assertEqual(parse_experience_range("5 Yrs"), (5.0, 5.0))

    def test_experience_match(self):
        self.assertTrue(matches_experience({"experience": "4-8 Yrs"}, 1, 6))
        self.assertFalse(matches_experience({"experience": "8-10 Yrs"}, 1, 6))


class MCPRegistrationTests(unittest.TestCase):
    def test_expected_tools_are_registered(self):
        names = {tool.name for tool in asyncio.run(main.mcp.list_tools())}
        self.assertIn("search_naukri_jobs", names)
        self.assertIn("daily_job_search", names)
        self.assertIn("export_jobs_to_excel", names)

    def test_expected_resources_are_registered(self):
        uris = {str(resource.uri) for resource in asyncio.run(main.mcp.list_resources())}
        self.assertEqual(uris, {"naukri://preferences", "naukri://profile"})


if __name__ == "__main__":
    unittest.main()
