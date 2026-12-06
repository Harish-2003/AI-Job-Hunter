# AI Job Hunter — Telegram Group Edition

Daily notifications from configured company job boards and permitted public career sites, scheduled for **07:00 IST** on GitHub Actions. Manual execution is supported.

## Current job selection behavior

The bot filters **technical job titles only** (software engineering, backend/frontend, AI/ML, data, DevOps, QA, mobile, SAP and related roles). Sales, marketing, general management and other non-tech jobs are excluded. It includes **India-based openings only**, using India or recognized Indian cities in the job's stated location. Remote positions are eligible when explicitly listed for India; global, unspecified and foreign-only locations are excluded. There is **no years-of-experience eligibility restriction**, so entry-level and senior technical roles can both appear. No salary threshold is applied. A listing must still have a title, company and valid HTTPS application URL; sites whose access rules prohibit collection are skipped.

The notifications are **sorted by the minimum experience mentioned in the listing, lowest first** (0 years, 1 year, 2 years, and so on). Internship/graduate job titles without stated years are placed after numeric experience listings, followed by other jobs with unknown experience. Experience extraction from text is approximate, so verify requirements on the employer's page.

To maximize variety, the bot **selects one unseen job per company first**. If fewer than **50 companies** have unseen jobs, it fills the remaining slots with additional unseen jobs from those companies in fair rounds, up to **50 total**. The final selection is ordered by experience ascending. Equal-priority jobs rotate deterministically each day rather than always favoring the same company.

Previously notified job IDs are stored in `data/state.json`. An identical application URL is not sent twice, regardless of experience or title; new openings from the same company can be sent later.

## Sources

Public Greenhouse, Lever and Ashby ATS endpoints in `config.json` are checked on **every scheduled or manual run**, alongside the configured public career-page sources. ATS board identifiers are not guaranteed to be live or successful.

Additional monitored career sites/directory pages include:

- Wipro, Capgemini and Cognizant careers
- Capgemini India job-search page
- Hyderabad Startups Map jobs page
- Bangalore Startup Map hiring and example company profile pages

The `career_scraper.py` module extracts `JobPosting` JSON-LD and calls `directory_scraper.py` for recognized visible Apply cards on startup directories. It respects robots rules and only accesses bounded sets of public pages. Some sites render listings in JavaScript or use unsupported markup; their extraction may still return **zero**. A configured source is not a guarantee that all of its advertised openings have been collected.

The `data/scrape_report.json` file records source-level extraction counts, matching counts, errors, and sample links from successful runs. `data/instagram_jobs.json` separately exports up to **30** currently available records. Telegram is limited to **50** unseen records per run. The Instagram JSON feed is for a separate publishing integration; this repository does not directly publish Instagram content.

## Run and set up

1. Add `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` to GitHub Actions secrets. Add your bot to the destination Telegram group with permission to send messages.
2. Allow GitHub Actions workflow write permissions so the bot can save its JSON history, Instagram feed, and scrape report.
3. Open **Actions → AI Job Hunter → Run workflow** to run manually. GitHub's daily schedule uses `30 1 * * *` (01:30 UTC / 07:00 IST); execution may be delayed.
4. Inspect **Run hunter** logs and `data/scrape_report.json` for source diagnostics.

Local commands:

```bash
python -m pip install "beautifulsoup4>=4.12,<5"
python -m unittest discover -s tests -v
python main.py --dry-run
```

The workflow installs Python 3.12 and BeautifulSoup, runs tests, sends Telegram notifications and persists data in GitHub. It has a 20-minute timeout.

## Limitations and safety

This is not a universal jobs search, LinkedIn or Naukri scraper, or auto-application agent. It does not bypass authentication, CAPTCHAs, rate limits or robots restrictions. The extractor uses URLs from public pages and APIs; job details can be stale, and direct application links must be verified. The experience ranking is based on recognized numbers mentioned in job descriptions and can misinterpret other year references. No LLM inference or paid AI API is required.

Relevant documentation:

- https://developers.greenhouse.io/job-board.html
- https://github.com/lever/postings-api
- https://developers.ashbyhq.com/docs/public-job-posting-api
- https://core.telegram.org/bots/api
