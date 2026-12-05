# AI Job Hunter — Telegram Group Edition

Free daily notifications for **popular software development and AI jobs in India** at **07:00 IST**. Posts mentioning a minimum requirement of **0–6 years of experience** qualify. Job descriptions with no recognizable experience requirement remain eligible for manual review. No salary minimum or candidate match score; **only one Telegram button: View Job**. Up to **30 jobs per day**.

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

It includes familiar development and AI titles (software engineer, SDE, Java, Python, backend, frontend, full stack, AI/ML, QA, DevOps, data engineering and similar roles) with locations mentioning India or a recognized Indian city. Unrelated roles, such as sales, management and IT support, are excluded. Experience parsing looks for numeric minimums like 2-4 years, 6+ years or 5 years of experience; postings clearly stating minimum experience above 6 are excluded, while ambiguous or unspecified experience stays eligible. Ranges extending above 6 are retained if their stated minimum is 6 or less. Titles containing 'Senior' are not rejected automatically. It displays years of experience when found in job text, otherwise Not specified (or an indicative entry-level label). Skills are keywords **mentioned** in descriptions, not guaranteed mandatory requirements. Salary is shown only if an LPA figure can be recognized. Verify everything on the actual job listing.

The system sends a daily summary and up to max_alerts unseen jobs. Existing job history remains in data/state.json and prevents repeat notifications after the upgrade. Old Telegram messages retain their old buttons, but newly sent job messages have View Job only. Group notifications cannot auto-apply.

If your GitHub repository is public, its job history is visible in the repository and commit history; never commit secrets. Bot API rate limits and GitHub Actions free usage limits apply.

API documentation:
- https://developers.greenhouse.io/job-board.html
- https://github.com/lever/postings-api
- https://developers.ashbyhq.com/docs/public-job-posting-api
- https://core.telegram.org/bots/api
