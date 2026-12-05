# AI Job Hunter
Personal India software engineering job alerts at 07:00 IST daily. Python 3.12, standard library only. Public ATS read APIs, Telegram, optional Groq. No paid service required within free quotas.

## Setup (Windows or Linux)
1. Extract this ZIP. Create a **private** GitHub repository named AI-Job-Hunter. From this directory run `git init`, `git add .`, `git commit -m "Initial job hunter"`, `git branch -M main`, `git remote add origin https://github.com/YOUR_USERNAME/AI-Job-Hunter.git`, `git push -u origin main`. Ensure the hidden .github directory is included.
2. In Telegram open https://t.me/BotFather, send /newbot and copy the token. Open your bot and send /start. Use a dedicated bot. In a local Python terminal run `python get_chat_id.py` and enter the token when prompted. Copy your numeric private chat ID.
3. GitHub repository Settings > Secrets and variables > Actions > New repository secret: add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID. Do not share tokens. Settings > Actions > General: allow workflow write permissions if required by your organization. The workflow commits state to the default branch; branch protection must permit it.
4. Optional: create a free-tier key at https://console.groq.com/keys and add GROQ_API_KEY as a secret. Under Actions Variables add GROQ_MODEL with a currently available free-tier model ID from the Groq console. Without both, deterministic ranking works normally. Only public job text and configured skills are sent to Groq.
5. Actions > AI Job Hunter > Run workflow. Verify Telegram delivery and state commit. Daily cron is 01:30 UTC = 07:00 IST. Schedules may be delayed. Monitor Actions failures and your usage allowance.
6. Edit config.json to customize skills, salary preference, daily limit and company board slugs. The starter slugs are candidates, not live-verified; remove invalid boards or add verified slugs from employer career URLs. This is not a global job search.

## Approval behavior
Telegram Approve records intent and sends an employer application link on the next daily run. For immediate processing, manually run the workflow with approvals_only checked. View job opens the employer site immediately. Skip records a decision. **No automatic form filling or submission is implemented**: public listing APIs do not provide applicant submission credentials, and application forms vary. Review and submit manually. Telegram retains pending updates for at most about 24 hours; process approvals promptly, and use View job if an approval expires. Do not configure a webhook on this bot.

## Local testing
`python -m unittest discover -s tests`
`python main.py --dry-run` fetches live boards and prints matches without Telegram or AI or state writes. For a real local run set the same environment variables as the workflow (PowerShell: `$env:TELEGRAM_CHAT_ID = '123'`).

## Matching and limitations
India location strings only (including explicitly India-based remote roles); generic remote jobs excluded to avoid foreign-only roles. Broad engineering title matching, senior title and some high-experience requirement exclusions. Scores are heuristics, not probabilities. Salary preference is 10 LPA: recognizable LPA ranges entirely below 10 are excluded; undisclosed or unrecognized compensation is retained. No salary estimates. First run includes existing openings, subsequent runs suppress previously notified URLs; daily cap means unseen backlog may appear later. Board failures are counted and all-board failure raises an error. State is stored in Git; keep repo private. If state push fails after notification, duplicates are possible. No live API or credentials test was performed during packaging. Free quotas and API availability can change.

## API references
- https://developers.greenhouse.io/job-board.html
- https://github.com/lever/postings-api
- https://developers.ashbyhq.com/docs/public-job-posting-api
- https://core.telegram.org/bots/api
- https://docs.github.com/en/actions/using-workflows/events-that-trigger-workflows#schedule
