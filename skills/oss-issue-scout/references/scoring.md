# How issues are scored

Every issue gets four sub-scores plus an availability factor, combined into a **0–100 overall score**.

```
ease    = 10 − (complexity − 1) × 2.5            # complexity 1 → 10, 5 → 0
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

## Complexity (1–5): how hard it is to start; lower is easier
Starts at 3.
- Easy labels (`documentation`, `typo`, `easy`, `first-timers-only`, `size: s`…) → −1 each, at most −2
- Hard labels (`refactor`, `difficulty: hard`, `size: l`, `epic`, `rfc`…) → +1 each, at most +2
- Text suggesting a small change (typo, rename, add a test, update docs) → −0.5
- Text touching risky areas (refactor, migration, concurrency, memory leak) → +1
- Issue points to concrete files, code or repro steps → −0.5 (the scope is clear)
- Description under 80 characters → +0.5 (vague); over 4,000 characters → +0.5 (involved)

| Score | Label | Typical effort |
|---|---|---|
| 1–1.5 | Trivial | under an hour |
| 2–2.5 | Easy | a few hours |
| 3–3.5 | Moderate | 1–2 days |
| 4–5 | Challenging / Hard | several days or more |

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
Every threshold lives in `scout.json`. To get easier issues, add `"labels": ["good first issue", "documentation"]`. To favour bigger projects, raise `min_stars` to 2000. To match your interests, set `"topics": ["cli", "machine-learning"]`.
