# Scheduling oss-issue-scout

Pick whichever fits how you work. Every option can use `--seen-file` so you never get the same issue twice.

## 1. GitHub Actions (recommended, nothing to keep running)

The workflow at `.github/workflows/daily-scout.yml` is already set up.

**Change when it runs.** Edit the `cron` line. Times are in **UTC**:

| You want | cron |
|---|---|
| 4× a day, 08:17–20:17 Pakistan (default) | `17 3-15/4 * * *` |
| Once a day, 08:17 Pakistan (UTC+5) | `17 3 * * *` |
| Weekdays 08:30 India (UTC+5:30) | `0 3 * * 1-5` |
| Mondays 09:00 London (UTC+0) | `0 9 * * 1` |
| Every 12 hours | `0 */12 * * *` |

Use [crontab.guru](https://crontab.guru) to check an expression.

**Why it runs several times a day.** Good first issues in popular projects are often claimed within an hour of being posted, and GitHub's scheduler can start runs hours late when it's busy (it's worst at the top of the hour, so keep the minute at something like `:17`). Each run only shows issues you haven't seen yet, so extra runs never repeat picks. Set `DIGEST_TZ` in the workflow to show your own time in the digest title.

**Change what it finds.** Edit `scout.json`.

**Run it now.** Go to Actions → *Daily issue scout* → *Run workflow*. You can override the languages and pick count there.

**Notifications.** Each run opens a `daily-picks` issue. Make sure you're *watching* your own repo (Watch → All activity, or Custom → Issues) to get the email.

**Optional: a personal token.** The built-in `GITHUB_TOKEN` works. If you hit search limits, create a fine-grained token with *no permissions* (public data only) and add it as the repository secret `SCOUT_TOKEN`.

**Discord / Slack alerts.** Create an incoming webhook (Discord: Channel settings → Integrations → Webhooks; Slack: an *Incoming Webhooks* app). Then add its URL as a repository secret named `SCOUT_WEBHOOK_URL` (Settings → Secrets and variables → Actions). Each run posts a short digest there.

**More options.** A manual run (*Run workflow*) lets you pick a preset, languages, labels, a repo watchlist, the number of picks, and whether to open a digest issue. Reports older than `KEEP_DAYS` (default 30) are deleted automatically.

**Troubleshooting**
- *"Resource not accessible by integration"*: go to Settings → Actions → General → Workflow permissions and select **Read and write permissions**.
- *The schedule stopped*: GitHub pauses scheduled workflows after 60 days without repo activity. The daily report commits normally prevent this; if it does pause, re-enable it from the Actions tab.

## 2. Claude scheduled task

With the skill installed, ask Claude something like:

> Every weekday at 9am, run oss-issue-scout for Python and TypeScript, show me the top 5, and write a contribution brief for the best one.

Claude runs the finder, ranks the picks for your level and prepares the brief. You can change or pause it any time from your scheduled tasks.

## 3. Your own machine

**macOS / Linux (cron)**: `crontab -e`, then:
```cron
17 9 * * * cd ~/oss-issue-scout && GITHUB_TOKEN=ghp_xxx python3 skills/oss-issue-scout/scripts/find_issues.py --out-dir reports --seen-file reports/seen.json --quiet
```

**Windows (Task Scheduler)**, in PowerShell:
```powershell
$action  = New-ScheduledTaskAction -Execute "python" `
  -Argument "skills\oss-issue-scout\scripts\find_issues.py --out-dir reports --seen-file reports\seen.json --quiet" `
  -WorkingDirectory "D:\Work\Projects\oss-issue-scout"
$trigger = New-ScheduledTaskTrigger -Daily -At 9:17am
Register-ScheduledTask -TaskName "oss-issue-scout" -Action $action -Trigger $trigger
```
Store the token once with `setx GITHUB_TOKEN ghp_xxx`. Open `reports\latest.md` to see the picks.
