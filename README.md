# AI Job Hunter — Telegram Group Edition

Free daily notifications for **popular software development, AI, and SAP jobs in India** at **07:00 IST**. Public ATS APIs run daily, and a curated set of product/service company career pages is checked on **every scheduled or manual workflow execution**. Jobs with a recognizable stated experience interval overlapping **0–6 years** qualify. Listings with no recognizable numeric experience requirement are excluded. No salary minimum or candidate match score; **only one Telegram button: View Job**. Up to **50 Telegram job alerts per run**.

## Setup

1. Create a Telegram bot through https://t.me/BotFather. Add it to your group, allowing it to post messages.
2. Find your group's numeric chat ID. For public groups, use the Telegram getChat API with your bot token and the group username. Do not share the token or a URL containing it.
3. GitHub Settings → Secrets and variables → Actions: add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID. Existing secrets remain valid.
4. GitHub Settings → Actions → General: allow workflow write permissions so notified job IDs can be saved to data/state.json.
5. Run Actions → AI Job Hunter → Run workflow to test. The daily schedule is 01:30 UTC / 07:00 IST; actual start may be delayed.
6. Edit config.json to adjust board identifiers, skill names, or max_alerts.

Locally, run: `python -m unittest discover -s tests -v`
Preview without sending Telegram messages: `python main.py --dry-run`
The workflow installs BeautifulSoup (`beautifulsoup4`) for visible job-card extraction; no Groq API key is needed. Both ATS boards and the permitted career-page scrapers now run on **every trigger**, including daily GitHub Actions and manual runs. Use `python main.py --dry-run` to preview them without sending Telegram messages.

## Discovery and limitations

The script retrieves public listings from configured Greenhouse, Lever and Ashby ATS boards, plus selected public career pages (only when site robots rules allow). Seven additional Lever product-company board identifiers were added based on their public India career pages: Drivetrain, HighLevel, Spreetail, Resilinc, Safe Security, Entrata and Keyloop. The recruiter API endpoints themselves are not all runtime-verified; failed or zero-result boards are logged. The career-page configuration initially lists Wipro, Capgemini and Cognizant (service companies), with verified public example job URLs and limited sitemap discovery. Company career pages accept structured JobPosting data. Startup directories can also supply visible job cards with a recognizable engineering title, company name, and direct HTTPS Apply link when those are included in server-rendered HTML. Not all career sites offer such data, and the scan does not guarantee any new job. The bot does not bypass logins, CAPTCHAs, robots restrictions or access controls. It is not an exhaustive crawler of all product and service companies.

It includes familiar development, AI-agent and SAP titles (software engineer, SDE, Java, Python, backend, frontend, full stack, AI/ML, AI Agent, Agentic AI, SAP Consultant, SAP ABAP, SAP FICO, SAP Basis, QA, DevOps, data engineering and similar roles) with locations mentioning India or a recognized Indian city. Unrelated roles, such as sales, management and IT support, are excluded. Experience parsing looks for patterns like 2-4 years, 6+ years and 5 years of experience. Listings with no recognized numeric experience requirement, requirements above 6 years are excluded. A 0–2 year range and 0 years of experience are both included; a 6+ requirement is included because it permits 6-year applicants. Extraction from unstructured job text is approximate; always verify the required years on the job page. Titles containing 'Senior' are not rejected automatically. It displays years of experience mentioned in job text. Skills are keywords **mentioned** in descriptions, not guaranteed mandatory requirements. Salary is shown only if an LPA figure can be recognized. Verify everything on the actual job listing.

The system includes fresher jobs with explicit **0 years of experience** while prioritizing openings compatible with **2 years of experience**, then required experience ascending (3, 4, 5, 6), followed by 1-year and 0-year opportunities. The bot first sends **one job per eligible company**, preferring that company's most relevant experience requirement. If fewer than 50 distinct companies have unseen jobs, it **fills the remaining slots with additional unseen openings**, distributing them in rounds across available companies rather than taking all jobs from one board. Within the same experience priority, the company/job order rotates pseudo-randomly **each UTC day**, so it does not always favor Databricks, Zscaler or another alphabetically early board. The rotation is repeatable during the same day. The expanded configuration has 28 ATS identifiers plus 3 curated service-company career-page sources; rotation cannot add companies that do not have eligible jobs or whose fetch/extraction fails. Companies may reappear on later days with different unseen jobs. The system sends a daily summary and up to max_alerts unseen jobs (currently 50). Existing job history remains in data/state.json and prevents repeat notifications after the upgrade. Old Telegram messages retain their old buttons, but newly sent job messages have View Job only. Group notifications cannot auto-apply.

If your GitHub repository is public, its job history is visible in the repository and commit history; never commit secrets. Bot API rate limits and GitHub Actions free usage limits apply.

### Hyderabad Startups Map

The public [Hyderabad Startups Map jobs board](https://hyderabadstartupsmap.lol/jobs) is checked on every trigger. The collector checks robots permissions and reads a bounded set of public pages. Besides structured JobPosting metadata, startup directories now have an HTML card parser for job title, company, location, and a direct HTTPS Apply link. This was implemented based on a screenshot of visible Hyderabad job cards; exact live DOM markup and JavaScript behavior remain **unverified**. Only actual parsed jobs can be notified. The parser does not bypass site restrictions or invent job descriptions.

### Bangalore Startup Map

The public [Bangalore Startup Map](https://www.bangalorestartupmap.com/) has a [hiring view](https://www.bangalorestartupmap.com/?hiring=1) and individual startup profiles listing open roles. It is registered as a robots-aware startup-directory source checked on every trigger, alongside Hyderabad Startups Map. Initial seed pages include Sarvam AI, Toddle, Kirana Club, Teachmint, and Bosch Global Software Technologies. The scanner tries structured JobPosting metadata and visible job cards with direct HTTPS Apply links. The site's actual HTML structure/API and robots access for automated clients are **not yet verified**. A startup profile or aggregate count alone is not a valid job alert. If the source returns zero, it needs an approved dedicated parser or documented feed. It does not extract all of the thousands of listings displayed on the map just by being registered.

### Scrape diagnostics and Capgemini India search

A new `data/scrape_report.json` is saved on successful workflow runs. It reports each configured career-page source's number of parsed jobs, the number that match the notification filter, error status, and a few example URLs. This helps distinguish fetching a page from actually extracting valid openings. It does not store arbitrary raw webpage content.

The additional [Capgemini India job-search URL](https://www.capgemini.com/careers/join-capgemini/job-search/?page=1&size=11&country_code=en-in) is also configured. Its real-time HTML/API response is not verified yet, so it may still yield zero parsed jobs.

Startup-directory jobs that explicitly omit years of experience can be included only for non-senior engineering roles, ranked after jobs with known matching experience. Telegram clearly labels them **Not specified (verify on employer page)**. This is not a guarantee that a candidate with 0–6 years qualifies.

### Adding more product or service companies

1. Prefer a public ATS endpoint where available: add a verified board slug to the corresponding `boards` list in `config.json`.
2. For other public company career pages, add a `career_pages` entry containing the official HTTPS homepage, company name, category, and verified job-page seed URLs. The scanner also looks through up to eight public sitemaps and checks a bounded set of candidate job pages; the visible startup job card parser also handles recognizable server-rendered Apply cards.
3. Check the site's terms and robots policies. Never add protected pages or bypass anti-bot controls. If the site has no accessible structured listings, implement a site-specific, permitted extractor with tests instead of inventing jobs.
4. Look for `Career page COMPANY: N structured jobs` and `FAILED career page` in Actions logs; not every scraped job passes the India and experience filters.

**Scope:** No static list can include every product or service company worldwide. This is an expandable starting registry, not a claim of comprehensive coverage. Notifications are limited to previously unseen eligible roles; increasing sources will not necessarily fill all 50 Telegram slots every day.

API documentation:
- https://developers.greenhouse.io/job-board.html
- https://github.com/lever/postings-api
- https://developers.ashbyhq.com/docs/public-job-posting-api
- https://core.telegram.org/bots/api

## Instagram job data feed

The daily workflow also exports up to 30 currently-listed, filtered employer openings to `data/instagram_jobs.json`, including title, company, location, experience mentioned, skills mentioned and direct application URL. The Instagram export has a separate 30-job cap (configured as `max_instagram_jobs`) and uses the same diversity-first ordering: one per company before filling remaining slots with additional openings. This is a separate public feed from the *unseen-only* Telegram alerts: Telegram still alerts only on new job IDs, while the Instagram feed reflects currently fetched listings. Invalid/unreachable boards are not silently replaced with invented jobs. The Instagram carousel agent filters already-published job IDs and uses the three next unposted roles. The feed is refreshed on each successful scheduled or manual run (normally approximately 07:00 IST) and retains the timestamp of the actual collection run.
