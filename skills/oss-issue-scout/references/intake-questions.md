# Intake & decision questions

The skill **asks before it acts**. Every question offers a few ready-made choices, and the user can always **type their own answer** instead.

## How to ask

- **If a multiple-choice question tool is available** (for example `AskUserQuestion` in Claude Code or the Claude app), use it. Send up to 4 questions per call, 2–4 options each, put the recommended option first with "(Recommended)" in its label, and use `multiSelect` where several answers make sense. The tool always adds an "Other" box for free text.
- **Otherwise**, ask in chat as a short numbered list, letters for options, and end with *"Reply like `1b 2a 3c`, or just tell me in your own words."*
- Keep every question one line. Don't explain the tool or the flags. Just ask.
- **Never guess an answer the user can give.** If they skip a question, use the default marked ★ and say so in one line.
- **Unattended runs** (scheduled task, CI, nobody replying): don't ask. Use the saved profile (`scout.local.json` / `scout.json`), or the defaults, and state which you used at the top of the result.

---

## Round 0: saved profile (only if one exists)

If `scout.local.json` (or `scout.json`) exists, read its `_summary` line and ask:

| Q | Options |
|---|---|
| **Use your saved profile?** *(Python, TypeScript · first PR · an evening · docs + bugs)* | ★ Use it as is · Change a few things · Start over |

"Use it" → skip to scouting. "Change a few things" → ask only the questions they pick. "Start over" → Round 1.

## Round 1: who you are (one call, 4 questions)

| # | Question | Options (★ = default) | Maps to |
|---|---|---|---|
| 1 | **Which languages can you work in?** *(multi-select)* | Python · JavaScript / TypeScript · Go · Rust · *(Other: Java, C#, Ruby, PHP, Kotlin, C++…)* | `--languages` |
| 2 | **How much open-source experience do you have?** | ★ This is my first PR · A few PRs merged · Comfortable, many PRs · I maintain projects | preset: `beginner` · `intermediate` · `advanced` · `high-impact` |
| 3 | **What difficulty do you want?** *(multi-select)* | Tiny, under an hour · ★ Easy, a few hours · Medium, a day or two · Hard, several days or more | `--difficulty easy --max-complexity 2` · `easy` · `medium` · `hard` (combine picks: `--difficulty easy,medium`) |
| 4 | **What kind of work do you want?** *(multi-select)* | Docs & typos · Tests · Bug fixes · Features / DX | `--require-labels` / preset `docs` · `bugs`; tests → `--keywords test` |

## Round 2: where to look and how to rank (one call; offer to skip)

First ask: **"Want to fine-tune where I look, or use sensible defaults?"** ★ Defaults are fine · Fine-tune. If they choose fine-tune:

| # | Question | Options | Maps to |
|---|---|---|---|
| 5 | **Where should I look?** | ★ Any active project · Specific repos *(type them: owner/name)* · Companies/orgs *(type them)* · Topics *(AI, web, CLI, devtools…)* | — · `--repos` · `--orgs` · `--topics` |
| 6 | **Project size?** | ★ Any (300★+) · Small–medium (300–5k★, less competition) · Big names (5k★+) · Avoid mega-repos (≤ 20k★) | `--min-stars` / `--max-stars` |
| 7 | **What matters most in ranking?** | ★ Balanced · Easiest first · Biggest impact · Newest issues | `--sort score` · `easiest` · `impact` · `newest` |
| 8 | **How many picks?** | 3 · ★ 5 · 10 · 15 | `--top` |

## Round 3: keep it going? (ask once, after the first shortlist)

| # | Question | Options | Action |
|---|---|---|---|
| 9 | **Save these answers so I don't ask next time?** | ★ Yes, save my profile · No, just this once | run with `--save-profile scout.local.json` |
| 10 | **Want fresh picks on a schedule?** | ★ No, just now · Every day · Weekdays only · Once a week | create a scheduled task / point to the GitHub Action |
| 11 | **Where should picks go?** *(only if scheduled)* | ★ Here in Claude · GitHub issue in my repo · Discord / Slack *(paste webhook)* · CSV file | scheduled task / Action / `--notify` / `--format csv` |

---

## Decision points during the contribution

Ask at each of these moments, using the same style:

| When | Question | Options |
|---|---|---|
| After the shortlist | **Which one do you want to work on?** | Top 3 picks by title · Show me more options *(Other: a number or a URL)* |
| If they say picks feel off | **Were these too easy or too hard?** | Too easy, show Medium · Too hard, only Easy · Right level · Change my rules *(e.g. "Godot is hard for me")* → `difficulty_rules` |
| After reading the issue | **The fix looks like: _\<one-line plan\>_. How do you want to go?** | ★ Go with this plan · Explain the code first · Pick a different issue |
| Before claiming | **I drafted a claim comment. What next?** | ★ I'll post it myself (copy it) · Post it for me · Edit it first · Skip, just open a PR |
| Before setup | **What's your setup?** | Windows · macOS · Linux · *(Other)*; and "Already forked?" Yes · No |
| Before writing code | **How hands-on do you want to be?** | ★ Guide me step by step · Write the fix, I'll review · Just give me hints |
| Before the PR | **PR description is ready. What next?** | ★ I'll open it myself · Open it for me · Edit it first |
| After review comments | **How do you want to reply?** | ★ Draft replies for me · Help me understand the feedback · I've got it |
| After merge | **What next?** | ★ Find a similar issue in the same repo · Something a bit harder · Done for now |

"…for me" actions (posting comments, opening PRs, pushing) need the user's explicit choice **every time**. Never carry an earlier "yes" over to a new action.

---

## Answer → finder flags (quick reference)

```text
first PR + easy + docs/bugs       → --preset beginner --difficulty easy --require-labels documentation,docs,typo,bug
few PRs + easy/medium             → --preset intermediate --difficulty easy,medium
comfortable + hard                → --preset advanced --difficulty hard
tiny / under an hour              → --preset quick-wins  (easy + complexity ≤ 2)
comfortable + big names           → --preset advanced --min-stars 5000 --sort impact
under an hour                     → --preset quick-wins
specific repos                    → --repos owner/a,owner/b          (watchlist; skips star filters)
orgs                              → --orgs vercel,microsoft
topics                            → --topics machine-learning,cli
avoid mega-repos                  → --max-stars 20000
```

Always add `--seen-file reports/seen.json` for repeat runs, so the user never sees the same issue twice.
