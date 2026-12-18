<div align="center">

# 🎯 oss-issue-scout

**Find open-source issues that are simple to start, not yet claimed, and actually worth doing. Then let Claude coach you all the way to a merged PR.**

[![Tests](https://github.com/Abdullahahmad666/oss-issue-scout/actions/workflows/tests.yml/badge.svg)](https://github.com/Abdullahahmad666/oss-issue-scout/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)
![Claude skill](https://img.shields.io/badge/Claude-skill%20%2B%20plugin-D97757)
[![GitHub stars](https://img.shields.io/github/stars/Abdullahahmad666/oss-issue-scout?style=social)](https://github.com/Abdullahahmad666/oss-issue-scout/stargazers)

[Requirements](#-requirements--costs) · [Install](#-install) · [Use with Claude](#-use-it-with-claude) · [Command line](#-command-line) · [Presets](#-presets) · [Difficulty](#-difficulty-easy--medium--hard) · [Configuration](#%EF%B8%8F-configuration) · [Daily picks](#-get-fresh-picks-every-day) · [Scoring](#-how-scoring-works)

</div>

---

Most "good first issue" lists are full of issues that are **already taken**, sit in **abandoned repos**, or **don't matter much**. `oss-issue-scout` filters all of that out. It ranks what's left by **Impact**, **Difficulty**, **Priority** and **Repo Health**, and explains in plain English why each issue is a good pick. **Easy really means easy**: difficulty is checked against real issues, so a GPU rewrite never shows up as a "good first issue".

```mermaid
flowchart LR
    A[GitHub search<br/>good first issue · help wanted] --> B[Filter<br/>unassigned · no PR · active repo · not claimed]
    B --> C[Score<br/>impact · ease · priority · health]
    C --> D[Ranked picks<br/>+ reasons]
    D --> E[Claude coaches you<br/>brief → claim → fix → PR]
```

| | |
|---|---|
| 🐍 **Finder** | A Python script with no installs needed. Searches GitHub, filters, scores, and writes Markdown, JSON or CSV |
| 🤖 **Claude skill** | Senior open-source analyst + growth coach: shortlist → contribution brief → claim comment → setup → PR → review |
| ⏰ **Daily automation** | A GitHub Action, Claude scheduled task or cron job drops fresh picks every day, to GitHub issues, Discord or Slack |
| 🎛️ **Fully customizable** | 8 presets, a repo watchlist, orgs, topics, keywords, label rules, thresholds, score weights, sort order |

---

## ✅ Requirements & costs

| You need | For | Cost |
|---|---|---|
| An AI assistant that supports skills: the Claude app, Claude Code, or Cursor / Codex via `npx skills` | The coaching part (interview, contribution brief, claim comment, PR help) | Third-party service; some features or usage may need a paid plan from that provider |
| Python 3.10+ | The issue finder (`find_issues.py`) | Free |
| A GitHub token with **no scopes** (recommended) | Reading public data from the GitHub REST API, 5,000 calls/hour instead of 60 | Free |
| Node 16+ (optional) | Only for the `npx` installer | Free |
| GitHub Actions (optional) | Fresh picks several times a day | Free for public repositories |
| A Discord or Slack webhook (optional) | Getting picks in chat | Free |

No hosting, special hardware or paid edition. Everything in this repo is free and MIT-licensed, and the finder works on its own without any AI assistant.

**Use cases:** finding your first (or next) open-source issue · getting step-by-step help from claim to merged PR · daily fresh picks for a language or a list of projects · mentors, bootcamps and study groups sharing good starter issues · Hacktoberfest.

---

## 📦 Install

Pick **one**. All of them install the same skill.

### Option 1: Claude Code plugin (recommended for Claude Code)
Inside Claude Code:
```
/plugin install oss-issue-scout --marketplace Abdullahahmad666/oss-issue-scout
```
<details><summary>Older Claude Code versions (two steps)</summary>

```
/plugin marketplace add Abdullahahmad666/oss-issue-scout
/plugin install oss-issue-scout@oss-issue-scout
```
</details>

### Option 2: `npx skills` (Claude Code, Cursor, Codex, OpenCode and more)
```bash
npx skills add Abdullahahmad666/oss-issue-scout
```

### Option 3: this repo's own installer
```bash
npx github:Abdullahahmad666/oss-issue-scout install            # all projects  (~/.claude/skills)
npx github:Abdullahahmad666/oss-issue-scout install --project  # this project  (./.claude/skills)
```
Other commands: `uninstall`, `find`, `presets`, `init`, `package`, `doctor`. Run `help` for details.

### Option 4: Claude app (web / desktop)
Download `oss-issue-scout-skill.zip` from the [latest release](https://github.com/Abdullahahmad666/oss-issue-scout/releases/latest), or build it yourself with:
```bash
npx github:Abdullahahmad666/oss-issue-scout package
```
Then upload the zip in the Claude app's skills settings.

### Option 5: Manual
```bash
git clone https://github.com/Abdullahahmad666/oss-issue-scout.git
cp -r oss-issue-scout/skills/oss-issue-scout ~/.claude/skills/
```

### ✅ Then give it a GitHub token (strongly recommended)
Without a token, GitHub allows **60 API calls an hour**. With one, you get **5,000**.
```bash
gh auth login                    # easiest, if you use the GitHub CLI
# or: create a token with NO scopes at https://github.com/settings/tokens and
export GITHUB_TOKEN=ghp_xxx      # macOS/Linux
setx GITHUB_TOKEN ghp_xxx        # Windows (then open a new terminal)
```
Check everything with `npx github:Abdullahahmad666/oss-issue-scout doctor`.

---

## 🤖 Use it with Claude

Just ask in plain words:

> *"Find me 5 good first issues in Python. It's my first PR."*
>
> *"I know React and TypeScript and have done a few PRs. Find something with real impact I can finish this weekend."*
>
> *"Any easy issues in fastapi/fastapi or pydantic/pydantic?"*
>
> *"Help me contribute to pick #2."*

**It asks before it acts.** At every step Claude asks a short question with ready-made choices you can click. You can always **type your own answer** instead, and it works only to what you chose:

```
Which languages can you work in?        [Python] [JavaScript/TypeScript] [Go] [Rust]  or type: "Kotlin"
How much open-source experience?        [First PR (Recommended)] [A few PRs] [Comfortable] [Maintainer]
What difficulty?                        [Easy (Recommended)] [Medium] [Hard]   (pick one or more)
What kind of work?                      [Docs & typos] [Tests] [Bug fixes] [Features / DX]
```
Then, optionally: where to look (any project, your own repo list, orgs, topics), project size, ranking style, how many picks. It also asks whether to save your answers so it doesn't ask next time, and whether you want picks on a schedule. The full question bank is in [`references/intake-questions.md`](skills/oss-issue-scout/references/intake-questions.md).

What Claude does:

1. **Interview**: asks the questions above, including the difficulty you want, or reuses your saved profile if you confirm it.
2. **Scout**: turns your answers into the right preset and flags and runs the finder.
3. **Shortlist**: shows a ranked table and recommends its **top 3 for your level**, saying honestly which are warm-ups and which are portfolio pieces.
4. **Contribution brief**: once you pick one, it reads the whole issue thread, `CONTRIBUTING.md`, the PR template and the CI config. Then it tells you **what to change, where, how to test, and the project's rules**, and asks: *go with this plan · explain the code first · pick another*.
5. **Claim**: drafts a specific, polite "I'd like to work on this" comment, then asks: *I'll post it · post it for me · edit first · skip*.
6. **Build**: asks your OS and how hands-on you want it (*guide me step by step · write the fix and I'll review · just hints*), then walks you through fork → branch → fix → tests → commit in the project's style.
7. **PR and review**: drafts the PR description (`Fixes #N`), helps you answer review comments, and asks what you want to do next.

> Claude never posts comments, opens PRs or pushes anything unless you chose that option, every single time.

---

## 💻 Command line

```bash
# from a clone
python skills/oss-issue-scout/scripts/find_issues.py --preset beginner --languages python

# or without cloning
npx github:Abdullahahmad666/oss-issue-scout find --preset beginner --languages python
```

**Recipes**

| I want… | Command |
|---|---|
| Easy issues for a first PR | `--preset beginner --languages python,typescript` |
| Only Easy, only Medium, or only Hard | `--difficulty easy` · `--difficulty medium` · `--difficulty hard` |
| A step up from my first PRs | `--difficulty easy,medium` |
| Something done in under an hour | `--preset quick-wins` |
| Issues only in projects I like | `--repos fastapi/fastapi,pydantic/pydantic,encode/httpx` |
| Issues at a company I admire | `--orgs vercel,microsoft --languages typescript` |
| AI/ML projects only | `--topics machine-learning,llm --languages python` |
| Only bugs, nothing else | `--preset bugs` |
| Docs-only warm-ups | `--preset docs` |
| Big-name, high-impact work | `--preset high-impact --sort impact` |
| Skip mega-repos with lots of competition | `--max-stars 20000` |
| Only well-run projects | `--require-contributing --min-score 60` |
| Ease matters most to me | `--weights impact=0.2,ease=0.5,priority=0.1,health=0.2` |
| A spreadsheet | `--format csv > picks.csv` |
| Ping my Discord | `--notify https://discord.com/api/webhooks/...` |
| Never see the same issue twice | `--seen-file reports/seen.json` |

<details>
<summary><b>All flags</b></summary>

```
profile:          --config FILE  --preset NAME  --list-presets  --print-config
where to look:    --languages  --orgs  --repos  --topics  --keywords  --days
filters:          --labels  --exclude-labels  --require-labels  --min-stars  --max-stars
                  --difficulty easy,medium,hard  --max-complexity  --min-impact  --min-score
                  --require-contributing
                  --include-claimed
ranking & output: --sort score|impact|easiest|newest|priority  --weights k=v,…  --top N
                  --per-repo N  --format md|json|csv  --out-dir DIR  --seen-file FILE
                  --notify WEBHOOK_URL  --quiet
```
Settings are applied in this order, and later ones win: **defaults → `scout.json` (and its preset) → `--preset` → other flags**.
</details>

### Example output

```
| # | Score | Issue                             | Repo                  | Impact | Difficulty | Priority | Health |
|---|-------|-----------------------------------|-----------------------|--------|------------|----------|--------|
| 1 | 84    | Crash when config file is empty   | acme/widget (12,400★) | 7.5/10 | Easy       | Medium   | 9.6/10 |

## 1. Crash when config file is empty
- Impact: 7.5/10       — 12,400★ project; fixes a real problem (bug); 6 users upvoted it
- Difficulty: Easy     — 2/5, 1–3 hours; labelled for newcomers; small, well-defined change
- Status: open         — nobody has claimed it
- Contributing guide:  https://github.com/acme/widget/blob/main/CONTRIBUTING.md
```

---

## 🎚 Presets

| Preset | For | What it does |
|---|---|---|
| `beginner` | Your first PR | **Easy** only. `good first issue` / `first-timers-only` / `documentation`, repo must have a CONTRIBUTING guide, easiest first |
| `quick-wins` | Under an hour | **Easy** with complexity ≤ 2, last 14 days, easiest first, top 5 |
| `intermediate` | A few PRs done | **Easy + Medium**, ≥ 1,000★, impact ≥ 4 |
| `advanced` | Comfortable contributors | **Medium + Hard**. `help wanted` / `bug` / `enhancement`, ≥ 2,000★, impact ≥ 5, sorted by impact |
| `high-impact` | Portfolio work | ≥ 5,000★, impact ≥ 6, sorted by impact |
| `docs` | Docs-only warm-ups | **Easy** issues labelled documentation / docs / typo |
| `bugs` | Bug-fixing only | Beginner labels **and** a bug / regression / crash label |
| `hacktoberfest` | October | `hacktoberfest` + `good first issue`, last 45 days |

Use a preset with `--preset beginner`, or set `"preset": "beginner"` in `scout.json`. Your own settings still override it.

---

## ⚙️ Configuration

Put your defaults in **`scout.json`** (use `scout.local.json` for personal settings that git ignores).

The easiest way to create one is to **answer a few questions**. For each one, type a number, several numbers (`1,3`), or your own answer:
```bash
npx github:Abdullahahmad666/oss-issue-scout init                          # writes scout.json
npx github:Abdullahahmad666/oss-issue-scout init --file scout.local.json   # private profile
```
Or save the settings of any search with `--save-profile scout.local.json`. Or write it by hand, listing only what you want to change:

```json
{
  "preset": "beginner",
  "languages": ["python", "typescript"],
  "topics": ["cli", "developer-tools"],
  "max_stars": 50000,
  "top": 8
}
```

<details>
<summary><b>Every option</b> (also in <a href="scout.example.json"><code>scout.example.json</code></a>)</summary>

| Key | Default | Meaning |
|---|---|---|
| `preset` | `""` | One of the [presets](#-presets) |
| `languages` | `["python","typescript","javascript"]` | Repo languages to search. Empty = any |
| `orgs` | `[]` | Only these orgs/users |
| `repos` | `[]` | Watchlist of `owner/name` repos. Overrides languages/orgs and skips the star/activity filters |
| `topics` | `[]` | Only repos with one of these topics |
| `keywords` | `[]` | Words that must appear in the issue title/body |
| `days` | `30` | Only issues opened in the last N days |
| `labels` | `["good first issue","help wanted"]` | Labels to search. Each is a separate search |
| `exclude_labels` | `wontfix, invalid, duplicate, question, blocked, stale, needs triage…` | Drop issues with any of these |
| `require_labels_any` | `[]` | Keep only issues that also have one of these (e.g. `["bug"]`) |
| `min_stars` / `max_stars` | `300` / `0` | Repo star range (`0` = no max) |
| `max_comments` | `5` | Skip busy threads |
| `max_repo_idle_days` | `60` | Skip repos with no recent push |
| `difficulty` | `[]` | Levels to show: `"easy"`, `"medium"`, `"hard"`. Empty = all |
| `difficulty_bands` | `{"easy": 2.5, "medium": 3.5}` | Where the levels split on the 1–5 complexity scale |
| `difficulty_rules` | empty lists | Your own `easy_words` / `hard_words` (regex) and `easy_labels` / `hard_labels` |
| `max_complexity` | `5` | Finer limit: 1 trivial … 5 hard |
| `min_impact` | `0` | 0 … 10 |
| `min_score` | `0` | 0 … 100 |
| `require_contributing` | `false` | Only repos with a CONTRIBUTING guide |
| `include_claimed` | `false` | Also show issues someone asked for recently |
| `stale_claim_days` | `14` | After this many days, an unanswered "can I work on this?" counts as stale |
| `exclude_repos` / `exclude_owners` | `[]` | Never show these |
| `sort` | `"score"` | `score`, `impact`, `easiest`, `newest`, `priority` |
| `weights` | `impact .35, ease .25, priority .15, health .25` | How much each factor counts (auto-normalized) |
| `top` | `10` | Number of picks |
| `per_repo_limit` | `2` | Max picks from one repo |
| `max_repos` | `80` | Max repos looked up per run (API budget) |
| `webhook_url` | `""` | Discord/Slack/JSON webhook. Prefer the `SCOUT_WEBHOOK_URL` env var or secret |
</details>

---

## ⏰ Get fresh picks every day

### GitHub Actions (built in, free)
1. **Fork** this repo (or use it as a template).
2. Edit **`scout.json`** with your languages and preset.
3. Open **Actions**, enable workflows, then **Daily issue scout → Run workflow** to try it right away.

It runs **four times a day**: 08:17, 12:17, 16:17 and 20:17 Pakistan time (03:17–15:17 UTC). Good first issues in popular projects are often claimed within an hour, and GitHub can start scheduled runs hours late, so several runs get fresh issues to you sooner. Change the `cron:` line in [`daily-scout.yml`](.github/workflows/daily-scout.yml) to suit you. Each run:
- commits `reports/YYYY-MM-DD.md`, `.json` and `.csv` (later runs that day add `-HHMM`), keeping the last 30 days
- opens a **🎯 Issue picks** issue (GitHub emails you) and closes the previous one, but only when it found something new
- remembers what it showed (`reports/seen.json`), so you **never see the same issue twice**
- posts to **Discord/Slack** if you add a `SCOUT_WEBHOOK_URL` repository secret

A manual run lets you pick a preset, difficulty, languages, labels, a repo watchlist and the number of picks.

### Claude scheduled task
> *"Every weekday at 9am, run oss-issue-scout with the beginner preset for Python and TypeScript, show me the top 5, and write a contribution brief for the best one."*

### Your own machine
cron (macOS/Linux) or Task Scheduler (Windows). See [`docs/scheduling.md`](docs/scheduling.md).

---

## 🎯 Difficulty: Easy · Medium · Hard

| Level | Typical effort | Typical work |
|---|---|---|
| **Easy** | under an hour to half a day | docs, typos, a small bug with a repro, a missing test, an error message |
| **Medium** | 1–2 days | a UI feature across several files, a guide, a refactor in one area |
| **Hard** | several days or more | performance targets, GPU or native code, new clients and integrations, concurrency, OS-specific work |

Maintainer labels such as `difficulty: hard` or `size/XS` always win. Otherwise the level comes from the signals in the issue, and every pick shows its reasons. Checked against 65 real picks: **82% exact, and no hard issue ever shown as Easy** (the old scoring showed 10).

Choose levels with `--difficulty easy,medium` or `"difficulty": ["easy"]`. To tune it, move the cut-offs with `difficulty_bands`, or add your own words and labels:
```json
{ "difficulty_rules": { "hard_words": ["\\bgodot\\b", "kubernetes"], "easy_labels": ["quick win"] } }
```
Details: [`references/scoring.md`](skills/oss-issue-scout/references/scoring.md#difficulty-easy--medium--hard)

---

## 🧮 How scoring works

**Hard filters.** An issue is dropped if it is assigned, has a linked PR, is a busy thread, is too old, or sits in a repo that is small, archived, a fork or inactive. It is also dropped if someone recently commented *"can I work on this?"* (that detection is built in).

**Score (0–100):**
```
overall = (w₁·Impact + w₂·Ease + w₃·Priority + w₄·Health) × 10 × availability
```
| Factor | Based on |
|---|---|
| **Impact** (0–10) | Repo reach (log of stars), kind of fix (bug/security/a11y > feature > docs), 👍 reactions |
| **Ease** (from Difficulty, 1–5) | Maintainer difficulty labels first; then newcomer labels, performance or GPU work, concurrency, new integrations, refactors, platform-specific work, files touched, effort stated in the issue, vagueness |
| **Priority** (0–10) | Priority labels, milestones, how new the issue is |
| **Health** (0–10) | Recent pushes, CONTRIBUTING guide, code of conduct, license, GitHub community score |
| **Availability** | Open 1.0 · stale claim 0.75 · claimed 0.15 · has PR 0 |

Full details: [`skills/oss-issue-scout/references/scoring.md`](skills/oss-issue-scout/references/scoring.md)

---

## ❓ FAQ

<details><summary><b>I get few or no results</b></summary>

Add a GitHub token (see [Install](#-then-give-it-a-github-token-strongly-recommended)). Then widen the search: more `languages` or `labels`, a lower `min_stars`, more `days`, or a looser preset.
</details>

<details><summary><b>"Rate limit" messages</b></summary>

Without a token GitHub allows 60 calls an hour **per network**, and other apps on your connection share that budget. Run `gh auth login` or set `GITHUB_TOKEN`.
</details>

<details><summary><b>Is it safe? What does it access?</b></summary>

It only **reads** public GitHub data. A token with **no scopes** is enough. Nothing is posted anywhere unless you set a webhook, or you approve an action in Claude.
</details>

<details><summary><b>Windows: git says "dubious ownership"</b></summary>

`git config --global --add safe.directory <path-to-your-clone>`
</details>

---

## 🗂 Project structure

```
oss-issue-scout/
├── skills/oss-issue-scout/          ← the skill (what every installer copies)
│   ├── SKILL.md                     ← the workflow Claude follows
│   ├── scripts/find_issues.py       ← finder + scoring (Python standard library only)
│   ├── references/                  ← intake questions · scoring · contribution playbook · growth
│   └── templates/                   ← claim comment · PR description · contribution brief
├── .claude-plugin/                  ← Claude Code plugin + marketplace manifests
├── cli/oss-issue-scout.js           ← npx installer / runner (no dependencies)
├── .github/workflows/               ← daily scout · tests · release
├── tests/test_scout.py              ← 48 offline tests (fake GitHub client)
├── docs/scheduling.md
├── scout.json                       ← your profile
└── scout.example.json               ← every option
```

## 🤝 Contributing

Ideas, bug reports and PRs are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).
```bash
python -m unittest discover tests -v
```

## ⭐ Support

If this helped you land your first open-source PR, **star the repo** so more people can find it, and share it with a friend who wants to start contributing.

## 📄 License

[MIT](LICENSE) © 2026 Abdullah Ahmad. Free to use, modify and share, including commercially.
