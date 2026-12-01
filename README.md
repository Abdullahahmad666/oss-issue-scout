# 🎯 oss-issue-scout

[![Tests](https://github.com/Abdullahahmad666/oss-issue-scout/actions/workflows/tests.yml/badge.svg)](https://github.com/Abdullahahmad666/oss-issue-scout/actions/workflows/tests.yml)
[![Daily issue scout](https://github.com/Abdullahahmad666/oss-issue-scout/actions/workflows/daily-scout.yml/badge.svg)](https://github.com/Abdullahahmad666/oss-issue-scout/actions/workflows/daily-scout.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![No dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![License: MIT](https://img.shields.io/badge/license-MIT-yellow)

**Find open-source issues that are simple to start, not yet claimed, and worth doing. Then get coached all the way to a merged PR.**

Most "good first issue" lists are full of issues that are already taken, sit in abandoned repos, or don't matter much. `oss-issue-scout` filters those out and ranks what's left by **Impact**, **Complexity**, **Priority** and **Repo Health**, with a plain-English reason for every pick.

It comes in three parts:

| Part | What it does |
|---|---|
| 🐍 **Finder script** | Zero-dependency Python CLI. Searches GitHub, filters, scores and writes a Markdown/JSON report |
| 🤖 **Claude skill** | Turns Claude into a senior OSS analyst and growth coach: shortlist → contribution brief → claim comment → setup → PR → review |
| ⏰ **Daily automation** | A GitHub Action that drops fresh picks into your repo every day and opens an issue so GitHub notifies you |

---

## What a pick looks like

```
| # | Score | Issue                               | Repo                 | Impact | Complexity | Priority | Health |
|---|-------|-------------------------------------|----------------------|--------|------------|----------|--------|
| 1 | 84    | Crash when config file is empty     | acme/widget (12,400★)| 7.5/10 | Easy       | Medium   | 9.6/10 |

- Impact: 7.5/10       — 12,400★ project; fixes a real problem (bug); 6 users upvoted it
- Complexity: 2/5      — Easy, about 1–3 hours; issue points to concrete files/repro
- Status: open         — nobody has claimed it
- Contributing guide:  https://github.com/acme/widget/blob/main/CONTRIBUTING.md
```

## How it decides

**Hard filters.** An issue is dropped if it is assigned, has a linked PR, has a busy thread, is more than 30 days old, sits in a repo under 300★, or the repo is archived or idle. Issues where someone recently commented *"can I work on this?"* are dropped too.

**Score (0–100).**
```
overall = (0.35·Impact + 0.25·Ease + 0.15·Priority + 0.25·Health) × 10 × availability
```
- **Impact:** repo reach (stars), the kind of fix (bug, security or a11y beats docs), user 👍s
- **Complexity:** labels, scope clues (files and repro steps), risky keywords (refactor, concurrency)
- **Priority:** priority labels, milestones, freshness
- **Health:** recent pushes, CONTRIBUTING guide, code of conduct, license, GitHub community score

Full details: [`skills/oss-issue-scout/references/scoring.md`](skills/oss-issue-scout/references/scoring.md)

---

## Quick start: run it yourself

No installs needed, just Python 3.10+.

```bash
git clone https://github.com/Abdullahahmad666/oss-issue-scout.git
cd oss-issue-scout

# A token gives you 5,000 API calls/hour instead of 60. Either:
gh auth login                       # if you use the GitHub CLI
export GITHUB_TOKEN=ghp_xxx         # or a token with no scopes (public data only)
# Windows PowerShell:  $env:GITHUB_TOKEN="ghp_xxx"

python skills/oss-issue-scout/scripts/find_issues.py --languages python,typescript --top 10
```

Useful flags:

| Flag | Example | Meaning |
|---|---|---|
| `--languages` | `python,go` | Repo languages you can work in |
| `--labels` | `"good first issue,documentation"` | Labels to search |
| `--topics` | `cli,machine-learning` | Only repos with these topics |
| `--days` | `14` | Only issues opened in the last N days |
| `--min-stars` | `1000` | Skip smaller repos |
| `--top` | `5` | Number of picks |
| `--seen-file` | `reports/seen.json` | Never show the same issue twice |
| `--out-dir` | `reports` | Write `YYYY-MM-DD.md` / `.json` / `latest.md` |
| `--format` | `json` | Print JSON instead of Markdown |
| `--config` | `me.json` | Use a different profile file |

Or edit **`scout.json`** once and just run the script with no flags. Copy it to `scout.local.json` for personal settings that stay out of git.

---

## Use it as a Claude skill

The skill lives in [`skills/oss-issue-scout/`](skills/oss-issue-scout). With it, Claude will:

1. Ask about your stack, experience level and available time
2. Run the finder and show a ranked shortlist with its top 3 recommendations *for your level*
3. When you pick one, read the issue, every comment, `CONTRIBUTING.md`, the PR template and the CI config, then write you a **contribution brief** (what to change, where, how to test, the project's rules)
4. Draft your claim comment and PR description, following the project's conventions
5. Coach you through setup, the fix, review replies, and what to take on next

**Install:**
- **Claude Code:** copy `skills/oss-issue-scout` into `~/.claude/skills/` (personal) or `.claude/skills/` (per project)
- **Claude app:** zip the folder and upload it as a skill in your settings
  ```bash
  cd skills && zip -r ../oss-issue-scout-skill.zip oss-issue-scout
  # Windows PowerShell:
  # Compress-Archive -Path skills\oss-issue-scout -DestinationPath oss-issue-scout-skill.zip
  ```

Then just say: *"Find me 5 good first issues in TypeScript"* or *"Help me contribute to pick #2"*.

---

## Get fresh picks every day

### Option A: GitHub Actions (built in)
Fork or clone this repo and the [`Daily issue scout`](.github/workflows/daily-scout.yml) workflow runs every day at **04:17 UTC (09:17 in Pakistan)**. Each run:
- commits `reports/YYYY-MM-DD.md` and `.json`
- opens a **"🎯 Issue picks"** issue (GitHub emails you) and closes yesterday's
- records what it has shown in `reports/seen.json`, so picks are always new

Customise it by editing `scout.json` (languages, labels, stars…) and the `cron:` line in the workflow. To run it right now, open **Actions → Daily issue scout → Run workflow**.

### Option B: Claude scheduled task
Ask Claude: *"Every weekday at 9am, run oss-issue-scout for Python and TypeScript and give me 5 picks with contribution briefs for the top 2."*

### Option C: cron / Task Scheduler
See [`docs/scheduling.md`](docs/scheduling.md).

---

## Project structure

```
oss-issue-scout/
├── skills/oss-issue-scout/          ← the shareable Claude skill
│   ├── SKILL.md                    ← workflow Claude follows
│   ├── scripts/find_issues.py      ← finder + scoring (stdlib only)
│   ├── references/
│   │   ├── scoring.md              ← how every score is calculated
│   │   ├── contribution-playbook.md← fork → branch → test → PR, step by step
│   │   └── growth-strategy.md      ← how to grow from first PR to regular contributor
│   └── templates/                  ← claim comment, PR description, contribution brief
├── .github/workflows/
│   ├── daily-scout.yml             ← scheduled picks + digest issue
│   └── tests.yml                   ← CI
├── tests/test_scout.py             ← offline tests (fake GitHub client)
├── reports/                        ← daily reports land here
├── docs/scheduling.md
└── scout.json                      ← your search profile
```

## Contributing
Ideas, bug reports and PRs are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). Run the tests with:
```bash
python -m unittest discover tests -v
```

## License
[MIT](LICENSE) © Abdullah Ahmad
