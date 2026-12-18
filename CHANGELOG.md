# Changelog

## 1.2.1 — 2026-12-18

### Changed
- **Fresh picks sooner:** the daily workflow now runs at 08:17, 12:17, 16:17 and 20:17 Pakistan time (`17 3-15/4 * * *`) instead of once at 09:17. Popular good first issues are often claimed within an hour, and GitHub was starting the single daily run 5–7 hours late. Each run still only shows unseen issues, and opens no digest issue when nothing is new.
- Several runs a day keep separate reports (`YYYY-MM-DD.md`, then `YYYY-MM-DD-HHMM.md`).
- The digest issue title shows the run time in `DIGEST_TZ` (default `Asia/Karachi`).

### Fixed
- The word "benchmark" alone no longer marks an issue as performance work.

## 1.2.0 — 2026-12-15

### Changed
- **Difficulty you can trust.** Easy, Medium and Hard are now worked out from what the issue actually involves. Checked against 65 real picks: exact match went from 46% to **83%**, and hard issues shown as Easy went from 10 to **0**.
  - Maintainer difficulty labels (`difficulty: hard`, `size/XS`, `effort: low`…) override everything.
  - New signals: performance targets, GPU/native work, concurrency and flaky tests, new clients and integrations, refactors and ownership changes, OS-specific work, many places to change, try-and-report tasks, effort stated in the issue, vague descriptions.
  - Every pick lists its difficulty reasons.
- Presets use levels: `beginner`, `docs` and `quick-wins` → Easy, `intermediate` → Easy + Medium, `advanced` → Medium + Hard.
- The skill and `init` ask *"What difficulty do you want?"* (Easy / Medium / Hard, multi-select) instead of "how much time".

### Added
- `--difficulty easy,medium` and `"difficulty": [...]`.
- `difficulty_bands` to move the Easy/Medium/Hard cut-offs.
- `difficulty_rules` for your own easy/hard words (regex) and labels.
- A difficulty input on the daily workflow's manual run.
- 14 new tests (48 total).

## 1.1.0 — 2026-12-02

### Added
- **Asks before it acts:** the skill now interviews the user before every stage, covering profile, scope, ranking, issue choice, plan, claim comment, setup, PR and next steps. Each question has clickable choices, and users can always type their own answer. Full question bank and answer→flag mapping in `references/intake-questions.md`. Saved profiles are reused after a one-click confirmation, and unattended runs never block on questions.
- **Interactive `init`:** `npx … init` asks the same questions in the terminal (numbers, several numbers, or free text) and writes `scout.json`. `--yes` uses the defaults, `--file` picks another name.
- `--save-profile FILE` saves the current settings (only what differs from defaults and the preset) with a readable `_summary`.
- **Install anywhere:** a Claude Code plugin and marketplace (`/plugin install oss-issue-scout --marketplace Abdullahahmad666/oss-issue-scout`), `npx skills add Abdullahahmad666/oss-issue-scout`, and a zero-dependency `npx` CLI (`install`, `uninstall`, `find`, `presets`, `init`, `package`, `doctor`).
- **Presets:** `beginner`, `quick-wins`, `intermediate`, `advanced`, `high-impact`, `docs`, `bugs`, `hacktoberfest`.
- **Scopes:** repo watchlist (`--repos`), `--orgs`, `--keywords`, `--topics`.
- **Filters:** `--exclude-labels` (sensible defaults), `--require-labels`, `--max-stars`, `--max-complexity`, `--min-impact`, `--min-score`, `--require-contributing`, `stale_claim_days`.
- **Ranking:** `--sort score|impact|easiest|newest|priority`, custom `--weights`, `--per-repo`.
- **Output:** CSV, and Discord / Slack / JSON webhook notifications (`--notify`, `SCOUT_WEBHOOK_URL`).
- Daily workflow: preset, labels and watchlist inputs, a job summary, webhook support, 30-day report pruning, and no digest issue on empty days.
- Release workflow: GitHub Release with the skill zip, plus optional npm publish.
- CI: the npx CLI is tested on Ubuntu and Windows.

### Changed
- The skill moved to the standard `skills/oss-issue-scout/` layout.
- `scout.json` is now a short profile; `scout.example.json` lists every option.

## 1.0.0 — 2026-12-02
- First release: issue finder with Impact, Complexity, Priority and Health scoring, claim detection, the Claude skill, the daily GitHub Action, and docs.
