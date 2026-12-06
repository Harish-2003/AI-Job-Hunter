import json
import unittest
from unittest.mock import patch
from career_scraper import parse_jobpostings, scrape_company, permitted


class CareerPageTests(unittest.TestCase):
    def test_extract_verified_jsonld(self):
        job = {
            "@context": "https://schema.org",
            "@type": "JobPosting",
            "title": "Python Backend Engineer",
            "description": "2-4 years experience with Python",
            "jobLocation": {
                "@type": "Place",
                "address": {
                    "@type": "PostalAddress",
                    "addressLocality": "Hyderabad",
                    "addressCountry": "India"
                }
            }
        }
        page = '<html><script type="application/ld+json">' + json.dumps(job) + '</script></html>'
        found = parse_jobpostings(page, "https://careers.example.com/job/123", "Example")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["title"], "Python Backend Engineer")
        self.assertIn("India", found[0]["location"])
        self.assertEqual(found[0]["company"], "Example")

    def test_skip_generic_pages_and_unknown_locations(self):
        self.assertEqual(parse_jobpostings("<h1>Engineer</h1>", "https://a.example/job/123", "A"), [])
        structured = {"@type":"JobPosting", "title":"Engineer",
                      "description":"2 years experience", "jobLocationType":"TELECOMMUTE"}
        page = '<script type="application/ld+json">' + json.dumps(structured) + '</script>'
        parsed = parse_jobpostings(page, "https://a.example/job/123", "A")
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["location"], "")

    def test_disallowed_robots_skips_fetch(self):
        company = {"company":"Sample","homepage":"https://example.com",
                   "seeds":["https://example.com/job/123"]}
        with patch("career_scraper.permitted", return_value=False), \
             patch("career_scraper.fetch_html") as fetch:
            self.assertEqual(scrape_company(company, log=lambda *args:None), [])
            fetch.assert_not_called()

    def test_allowed_structured_page(self):
        posting = {"@type":"JobPosting","title":"AI Engineer",
                   "description":"2 years experience",
                   "jobLocation":{"address":{"addressCountry":"India"}}}
        page = '<script type="application/ld+json">' + json.dumps(posting) + '</script>'
        company = {"company":"Sample","homepage":"https://example.com",
                   "seeds":["https://example.com/job/123"]}
        with patch("career_scraper.permitted", return_value=True), \
             patch("career_scraper.discover_job_urls", return_value=[]), \
             patch("career_scraper.fetch_html", return_value=page):
            found = scrape_company(company, log=lambda *args:None)
        self.assertEqual(len(found), 1)

    def test_hyderabad_startup_jobs_board_registered(self):
        from main import CONFIG
        sources = [source for source in CONFIG["career_pages"]
                   if source["company"] == "Hyderabad Startups Map"]
        self.assertEqual(len(sources), 1)
        self.assertEqual(sources[0]["seeds"],
                         ["https://hyderabadstartupsmap.lol/jobs"])
        self.assertEqual(sources[0]["kind"], "startup-directory")

    def test_bangalore_startup_map_registered(self):
        from main import CONFIG
        sources = [source for source in CONFIG["career_pages"]
                   if source["company"] == "Bangalore Startup Map"]
        self.assertEqual(len(sources), 1)
        self.assertEqual(sources[0]["kind"], "startup-directory")
        self.assertIn("https://www.bangalorestartupmap.com/?hiring=1",
                      sources[0]["seeds"])
        self.assertTrue(all(url.startswith("https://www.bangalorestartupmap.com/")
                            for url in sources[0]["seeds"]))

    def test_no_untrusted_http_urls(self):
        data = {"@type":"JobPosting","title":"Engineer",
                "description":"2 years experience",
                "jobLocation":{"address":{"addressCountry":"India"}},
                "url":"http://example.com/job/123"}
        page = '<script type="application/ld+json">' + json.dumps(data) + '</script>'
        self.assertEqual(parse_jobpostings(page,"https://example.com/job/123","Example"), [])


if __name__ == "__main__":
    unittest.main()
