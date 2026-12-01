# Changelog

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
