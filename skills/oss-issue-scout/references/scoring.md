# How issues are scored

Every issue gets four sub-scores plus an availability factor, combined into a **0–100 overall score**.

```
ease    = 10 − (complexity − 1) × 2.5            # complexity 1 (trivial) → 10, 5 (hard) → 0
overall = (0.35·impact + 0.25·ease + 0.15·priority + 0.25·health) × 10 × availability
```

Impact carries the most weight because the goal is *simple yet impactful*. Ease and Health are next: an easy fix in a dead repo never gets merged.

## Hard filters (an issue is dropped if any apply)

| Filter | Why |
|---|---|
| Not labelled `good first issue` / `help wanted` (configurable) | Maintainers haven't asked for outside help |
| Has an assignee or a linked PR | Someone is already on it |
| More than `max_comments` comments (default 5) | Busy threads are usually claimed |
| Opened more than `days` ago (default 30) | Old issues are more likely stale or secretly taken |
| Repo under `min_stars` (default 300) | Filters out spam and contribution-farming repos |
| Repo archived, a fork, or idle > 60 days | Your PR would never be reviewed |
| Someone said "can I work on this?" < 14 days ago, or linked a PR | Claimed (unless `include_claimed`) |

## Impact (0–10): how much the fix matters
- **Reach:** `(log10(stars) − 2) × 2`, capped at 6. So 100★ → 0, 1k★ → 2, 10k★ → 4, 100k★ → 6.
- **Kind of change:** bug, regression, security, performance, accessibility, crash → **+2.5**; feature, tests, DX, i18n → **+1.5**; docs-only → **+0.5**.
- **Demand:** issues with 3 or more 👍 reactions get up to **+1.5**.

## Difficulty: Easy · Medium · Hard

Each issue gets a **complexity score from 1 to 5**, which maps to a difficulty level:

| Level | Complexity (default bands) | Typical effort | Typical work |
|---|---|---|---|
| **Easy** | ≤ 2.5 | under an hour to half a day | docs, typos, small bug with a repro, a missing test, an error message |
| **Medium** | 2.6 – 3.5 | 1–2 days | UI features across several files, a guide, a refactor in one area |
| **Hard** | > 3.5 | several days or more | performance targets, GPU/native code, new clients and integrations, concurrency, Windows/macOS/Linux-specific work |

### How it's worked out
**1. Maintainer labels win.** A label that states the difficulty sets it directly: `difficulty: easy|medium|hard`, `size/XS…XL`, `effort: low|high`, `level: beginner|advanced`, `E-easy` and similar.

**2. Otherwise, start at 2.5 and add signals:**

| Signal | Change |
|---|---|
| Labelled for newcomers (`good first issue`, `first-timers-only`, …) | −0.5 |
| Only `help wanted`, not marked for beginners | +0.5 |
| Docs-only labels | −0.5 |
| `refactor`, `performance`, `architecture`, `epic`, `rfc`… labels | +1 each (max +2) |
| `platform/*` labels | +0.5 each (max +1) |
| Title: typo, wording, README, docstring, add an example, error message, update docs | −1 |
| Title: "Verify / Try … and report back" (a test-and-report task) | −2 |
| Title: add tests | −0.25 |
| Issue says it's quick: "first-time friendly", "15–30 minutes", "small … task" | −0.75 |
| Performance or low-level work: speed targets ("takes 54 s; get it under 20"), memory leaks, GPU/CUDA/FP8, "benchmark it against…" | +1.5 |
| Concurrency, race conditions, hangs or flaky tests | +1.5 |
| A new feature or integration: adapter, provider, extension, client, realtime, `[Feature]`, "Support …" | +1 |
| A refactor or rewrite | +1 |
| An architecture or ownership change ("owns its…", "context loss", lifecycle) | +1 |
| Writing a full guide, gallery or tutorial | +0.5 |
| Many places to change ("61 skills", "45 rows") | +0.5 |
| Platform-specific: one OS in the title / two or more | +0.75 / +1.25 |
| Body mentions 7 or more source files | +0.5 |
| Body under 200 characters (scope unclear) | +0.5 |
| Issue says it's large: "a few days", "significant refactor" | +1 |

Each pick's report lists the reasons, for example *"Hard: performance / low-level work; help wanted, but not marked as a beginner issue"*.

### How accurate is it?
The rules were checked against **65 real issues** the daily scout picked, each labelled by hand with its true size.

| | Old scoring | New scoring |
|---|---|---|
| Exact level match | 46% | **82%** |
| Hard issues shown as Easy | 10 | **0** |
| Easy issues shown as Hard | 0 | **0** |

The remaining misses are borderline Medium/Easy cases, such as a small UI bug that turns out to touch several components. When unsure, Claude reads the issue and says so.

### Make it yours
```json
{
  "difficulty": ["easy", "medium"],
  "difficulty_bands": {"easy": 2.5, "medium": 3.5},
  "difficulty_rules": {
    "easy_words":  ["\\bcss\\b", "translation"],
    "hard_words":  ["\\bgodot\\b", "kubernetes", "webassembly"],
    "easy_labels": ["quick win"],
    "hard_labels": ["needs-investigation"]
  }
}
```
- `difficulty`: which levels to show. Empty means all. Flag: `--difficulty easy,medium`.
- `difficulty_bands`: move the cut-offs. Raise `easy` to 3 if you find most Medium picks easy.
- `difficulty_rules`: your own regex words (title + body) give −1 or +1 each. Your own labels set Easy (2.0) or Hard (4.5) outright.
- `max_complexity`: a finer limit on the 1–5 scale, for example `2` for "only tiny tasks".

## Priority (0–10): how much maintainers want it done soon
Base 2. A `priority: high`/`p0`/`p1`/`critical` label → +5; medium/`p2` → +3. Bug, regression or security labels → +1.5. On a milestone → +1.5. Opened this week → +1.5, in the last two weeks → +0.75.

## Repo health (0–10): will the PR be reviewed and merged?
Pushed to within 7 days → +4 (30 days → +3, 90 days → +1). Has a CONTRIBUTING guide → +2. Code of conduct → +1. License → +1. GitHub community health percentage → up to +2.

## Availability multiplier
| Status | Multiplier | Meaning |
|---|---|---|
| open | 1.0 | Nobody has asked for it |
| stale-claim | 0.75 | Someone asked more than 14 days ago without opening a PR. Politely ask whether it's still taken |
| claimed | 0.15 | Someone asked recently (hidden by default) |
| has-pr | 0 | A PR is already linked |

At most 2 issues per repo are shown, so you get variety.

## Tuning
Every threshold lives in `scout.json`. For easier or harder work, set `"difficulty"`. To get easier issues, you can also add `"labels": ["good first issue", "documentation"]`. To favour bigger projects, raise `min_stars` to 2000. To match your interests, set `"topics": ["cli", "machine-learning"]`.
