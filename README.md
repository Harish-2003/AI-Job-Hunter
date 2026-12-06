# AI Job Hunter — Telegram Group Edition

Free daily notifications for **popular software development and AI jobs in India** at **07:00 IST**. Jobs with a recognizable stated experience interval overlapping **1–6 years** qualify. Listings with no recognizable numeric experience requirement are excluded. No salary minimum or candidate match score; **only one Telegram button: View Job**. Up to **30 jobs per day**.

## Setup

1. Create a Telegram bot through https://t.me/BotFather. Add it to your group, allowing it to post messages.
2. Find your group's numeric chat ID. For public groups, use the Telegram getChat API with your bot token and the group username. Do not share the token or a URL containing it.
3. GitHub Settings → Secrets and variables → Actions: add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID. Existing secrets remain valid.
4. GitHub Settings → Actions → General: allow workflow write permissions so notified job IDs can be saved to data/state.json.
5. Run Actions → AI Job Hunter → Run workflow to test. The daily schedule is 01:30 UTC / 07:00 IST; actual start may be delayed.
6. Edit config.json to adjust board identifiers, skill names, or max_alerts.

Locally, run: `python -m unittest discover -s tests -v`
Preview without sending Telegram messages: `python main.py --dry-run`
No external Python dependencies or Groq API key are needed.

## Discovery and limitations

The script retrieves public listings from configured Greenhouse, Lever and Ashby ATS boards. The starter board identifiers are not individually live-verified. Failed boards are logged. This is not an all-platform search or LinkedIn scraper.

It includes familiar development, AI-agent and SAP titles (software engineer, SDE, Java, Python, backend, frontend, full stack, AI/ML, AI Agent, Agentic AI, SAP Consultant, SAP ABAP, SAP FICO, SAP Basis, QA, DevOps, data engineering and similar roles) with locations mentioning India or a recognized Indian city. Unrelated roles, such as sales, management and IT support, are excluded. Experience parsing looks for patterns like 2-4 years, 6+ years and 5 years of experience. Listings with no recognized numeric experience requirement, ranges ending below 1 year or minimums above 6 years are excluded. A 0–2 year range is included because it overlaps 1–6, and a 6+ requirement is included because it permits 6-year applicants. Extraction from unstructured job text is approximate; always verify the required years on the job page. Titles containing 'Senior' are not rejected automatically. It displays years of experience mentioned in job text. Skills are keywords **mentioned** in descriptions, not guaranteed mandatory requirements. Salary is shown only if an LPA figure can be recognized. Verify everything on the actual job listing.

The system prioritizes openings compatible with **2 years of experience**, then required experience ascending (3, 4, 5, 6), followed by 1-year-only opportunities. The bot first sends **one job per eligible company**, preferring that company's most relevant experience requirement. If fewer than 30 distinct companies have unseen jobs, it **fills the remaining slots with additional unseen openings**, distributing them in rounds across available companies rather than taking all jobs from one board. Within the same experience priority, the company/job order rotates pseudo-randomly **each UTC day**, so it does not always favor Databricks, Zscaler or another alphabetically early board. The rotation is repeatable during the same day. The current configuration has only 21 company boards; rotation cannot add companies that do not have eligible jobs or whose API requests fail. Companies may reappear on later days with different unseen jobs. The system sends a daily summary and up to max_alerts unseen jobs. Existing job history remains in data/state.json and prevents repeat notifications after the upgrade. Old Telegram messages retain their old buttons, but newly sent job messages have View Job only. Group notifications cannot auto-apply.

If your GitHub repository is public, its job history is visible in the repository and commit history; never commit secrets. Bot API rate limits and GitHub Actions free usage limits apply.

API documentation:
- https://developers.greenhouse.io/job-board.html
- https://github.com/lever/postings-api
- https://developers.ashbyhq.com/docs/public-job-posting-api
- https://core.telegram.org/bots/api

## Instagram job data feed

The daily workflow now also exports up to 30 currently-listed, filtered employer openings to `data/instagram_jobs.json`, including title, company, location, experience mentioned, skills mentioned and direct application URL. The Instagram export uses the same diversity-first ordering: one per company before filling remaining slots with additional openings. This is a separate public feed from the *unseen-only* Telegram alerts: Telegram still alerts only on new job IDs, while the Instagram feed reflects currently fetched listings. Invalid/unreachable boards are not silently replaced with invented jobs. The Instagram carousel agent filters already-published job IDs and uses the three next unposted roles. The feed is refreshed at approximately 07:00 IST and retains the timestamp of the actual collection run.
