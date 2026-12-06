import unittest
from directory_scraper import parse_directory_cards


class StartupDirectoryTests(unittest.TestCase):
    def test_hyderabad_visible_apply_cards(self):
        html = """
        <section>
          <article class="job-card">
            <h3>Data Engineer</h3>
            <span>Kanerika</span>
            <p>Hyderabad, Ahmedabad, Indore, India · Technology</p>
            <a href="https://jobs.example.com/kanerika/data-eng">Apply ↗</a>
          </article>
          <article>
            <h3>Area Collection Manager</h3>
            <span>Paytm</span>
            <p>Hyderabad, Telangana</p>
            <a href="https://jobs.example.com/sales">Apply ↗</a>
          </article>
        </section>
        """
        jobs = parse_directory_cards(html, "https://hyderabadstartupsmap.lol/jobs",
                                     "Hyderabad Startups Map", "Hyderabad, India")
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["company"], "Kanerika")
        self.assertEqual(jobs[0]["title"], "Data Engineer")
        self.assertEqual(jobs[0]["url"], "https://jobs.example.com/kanerika/data-eng")
        self.assertTrue(jobs[0]["experience_unspecified"])

    def test_no_application_link_no_job(self):
        html = '<article><h3>Backend Engineer</h3><span>Company</span></article>'
        self.assertEqual(parse_directory_cards(html, "https://example.com/jobs",
                                                "Map", "Hyderabad, India"), [])

    def test_reject_http_application_link(self):
        html = ('<article><h3>Backend Engineer</h3><span>Company</span>'
                '<a href="http://insecure.example/jobs/42">Apply</a></article>')
        self.assertEqual(parse_directory_cards(html, "https://example.com/jobs",
                                                "Map", "Hyderabad, India"), [])


if __name__ == "__main__":
    unittest.main()
