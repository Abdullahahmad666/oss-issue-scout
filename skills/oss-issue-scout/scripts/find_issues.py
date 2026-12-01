#!/usr/bin/env python3
"""
oss-issue-scout — find simple, unclaimed, impactful open-source issues.

Searches GitHub for open "good first issue" / "help wanted" issues that are
unassigned and have no linked pull request, enriches them with repository
health data, filters out issues someone has already claimed in the comments,
and ranks what is left by Impact, Complexity, Priority and Repo Health.

Pure Python standard library — no pip install needed.

Usage:
    python find_issues.py                         # uses scout.json if present
    python find_issues.py --languages python,go --top 5
    python find_issues.py --config my-profile.json --out-dir reports

Auth: set GITHUB_TOKEN (or GH_TOKEN), or be logged in with `gh auth login`.
Works without a token too, but GitHub then allows only ~60 API calls/hour,
so results are thinner.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

API = "https://api.github.com"
USER_AGENT = "oss-issue-scout/1.0 (+https://github.com/Abdullahahmad666/oss-issue-scout)"

DEFAULTS: dict = {
    # What you can work in. Matches the repository's primary language.
    "languages": ["python", "typescript", "javascript"],
    # Issue labels that signal "maintainers want outside help here".
    "labels": ["good first issue", "help wanted"],
    # Only issues opened within this many days (fresh = less likely taken).
    "days": 30,
    # Repos below this star count are skipped (filters out spam/farm repos).
    "min_stars": 300,
    # Skip issues with more comments than this (busy = probably claimed).
    "max_comments": 5,
    # Skip repos with no push in this many days (maintainers must be active).
    "max_repo_idle_days": 60,
    # How many issues to return.
    "top": 10,
    # Optional: only these repo topics (e.g. ["cli", "machine-learning"]). Empty = any.
    "topics": [],
    # Never show these repos ("owner/name") or owners.
    "exclude_repos": [],
    "exclude_owners": [],
    # Show issues even if someone recently said "I'll work on this".
    "include_claimed": False,
    # Cap on repos looked up per run (each costs API calls).
    "max_repos": 80,

    # ---- Where to look -------------------------------------------------------
    # Only search inside these GitHub orgs/users (e.g. ["microsoft", "vercel"]).
    "orgs": [],
    # Watchlist: only these repos ("owner/name"). Overrides languages/orgs.
    "repos": [],
    # Words that must appear in the issue title/body (e.g. ["cli", "test"]).
    "keywords": [],

    # ---- Label filters -------------------------------------------------------
    # Drop issues carrying any of these labels.
    "exclude_labels": ["wontfix", "invalid", "duplicate", "question", "blocked",
                       "on hold", "on-hold", "needs triage", "needs-triage", "stale",
                       "needs discussion", "waiting for feedback", "awaiting response"],
    # If set, keep only issues that ALSO carry one of these (e.g. ["bug"]).
    "require_labels_any": [],

    # ---- Quality thresholds --------------------------------------------------
    # Skip very large repos (0 = no limit). Huge repos = more competition.
    "max_stars": 0,
    # 1 (trivial) … 5 (hard). Hide anything harder than this.
    "max_complexity": 5,
    # 0 … 10. Hide anything with lower impact.
    "min_impact": 0,
    # 0 … 100. Hide anything with a lower overall score.
    "min_score": 0,
    # Only repos that have a CONTRIBUTING guide.
    "require_contributing": False,
    # A "can I work on this?" older than this many days counts as stale.
    "stale_claim_days": 14,

    # ---- Ranking & output ----------------------------------------------------
    # score | impact | easiest | newest | priority
    "sort": "score",
    # Max picks from the same repo.
    "per_repo_limit": 2,
    # How much each factor counts in the overall score (auto-normalised).
    "weights": {"impact": 0.35, "ease": 0.25, "priority": 0.15, "health": 0.25},
    # Discord/Slack/any webhook to post picks to. Prefer the SCOUT_WEBHOOK_URL
    # env var / secret so the URL isn't committed.
    "webhook_url": "",
}

# One-word profiles. Applied on top of defaults; your own settings still win.
PRESETS: dict[str, dict] = {
    "beginner": {
        "labels": ["good first issue", "first-timers-only", "documentation"],
        "max_complexity": 2.5, "require_contributing": True, "sort": "easiest",
    },
    "intermediate": {
        "labels": ["good first issue", "help wanted"],
        "max_complexity": 3.5, "min_impact": 4, "min_stars": 1000,
    },
    "advanced": {
        "labels": ["help wanted", "bug", "enhancement"], "max_comments": 8,
        "min_stars": 2000, "min_impact": 5, "sort": "impact",
    },
    "docs": {
        "labels": ["documentation", "docs", "good first issue"],
        "require_labels_any": ["documentation", "docs", "typo"], "max_complexity": 2.5,
    },
    "bugs": {
        "labels": ["good first issue", "help wanted"],
        "require_labels_any": ["bug", "type: bug", "kind/bug", "regression", "crash"],
    },
    "quick-wins": {
        "days": 14, "max_complexity": 2, "sort": "easiest", "top": 5,
    },
    "high-impact": {
        "min_stars": 5000, "min_impact": 6, "sort": "impact",
    },
    "hacktoberfest": {
        "labels": ["hacktoberfest", "good first issue"], "days": 45,
    },
}
SORTS = ("score", "impact", "easiest", "newest", "priority")

# --------------------------------------------------------------------------- #
# Label / text vocab used by the scoring model (all lowercase).
# --------------------------------------------------------------------------- #
EASY_LABELS = {
    "documentation", "docs", "typo", "easy", "beginner", "beginner-friendly",
    "first-timers-only", "good-first-pr", "low hanging fruit", "low-hanging-fruit",
    "small-fix", "size: s", "size: xs", "size/s", "size/xs", "difficulty: easy",
    "difficulty/easy", "effort: low", "effort/low", "e-easy", "complexity: low",
}
HARD_LABELS = {
    "refactor", "architecture", "breaking change", "breaking-change", "epic",
    "difficulty: medium", "difficulty: hard", "difficulty/medium", "difficulty/hard",
    "size: m", "size: l", "size: xl", "size/m", "size/l", "effort: medium",
    "effort: high", "e-medium", "e-hard", "complexity: medium", "complexity: high",
    "needs design", "needs-design", "rfc",
}
HIGH_IMPACT_LABELS = {
    "bug", "type: bug", "kind/bug", "regression", "security", "performance",
    "perf", "accessibility", "a11y", "crash", "data loss", "silent-failure",
}
MEDIUM_IMPACT_LABELS = {
    "enhancement", "feature", "type: feature", "kind/feature", "tests", "testing",
    "dx", "user-experience", "ux", "i18n", "internationalization", "has-repro",
}
DOCS_LABELS = {"documentation", "docs", "typo", "markdown"}
PRIORITY_HIGH = re.compile(r"\b(p0|p1|critical|urgent|high|blocker)\b")
PRIORITY_MED = re.compile(r"\b(p2|medium|normal)\b")

EASY_TEXT = re.compile(
    r"\b(typo|rename|spelling|broken link|dead link|add (a |an )?(test|example|docstring)|"
    r"update (the )?(docs|readme|documentation)|missing (doc|type|translation)|"
    r"one[- ]line|small fix|simple fix)\b", re.I)
HARD_TEXT = re.compile(
    r"\b(refactor|migrate|migration|redesign|rewrite|architecture|concurrency|"
    r"race condition|thread[- ]safe|deadlock|memory leak|breaking change|rfc)\b", re.I)
SCOPE_HINT = re.compile(r"(```|`[\w./-]+\.(py|ts|tsx|js|jsx|go|rs|java|kt|rb|md|json|ya?ml)`|"
                        r"\b[\w/-]+\.(py|ts|tsx|js|jsx|go|rs|java|kt|rb)\b|steps to reproduce|"
                        r"expected behaviou?r|acceptance criteria)", re.I)

# Someone saying they're taking the issue.
CLAIM_TEXT = re.compile(
    r"(\bi('| a)?m (currently )?(working|on it|taking)|\bi am (currently )?(working|on it|taking)|"
    r"\bcan i (work|take|pick|try|grab|be assigned)|\bassign (this |it )?(issue )?(to )?me\b|"
    r"\bi('d| would) (like|love) to (work|take|pick|try|contribute|help)|"
    r"\bi('ll| will) (take|work|pick|try|handle|open a pr)|\bworking on (this|it)\b|"
    r"\bmay i (work|take)|\blet me (take|work|try)|^/assign|\bplease assign\b|\bclaim(ing)?\b)",
    re.I | re.M)
PR_LINK = re.compile(r"github\.com/[\w.-]+/[\w.-]+/pull/\d+|\bopened (a )?pr\b|\bpr (is )?up\b", re.I)


# --------------------------------------------------------------------------- #
# HTTP
# --------------------------------------------------------------------------- #
class GitHub:
    def __init__(self, token: str | None, verbose: bool = True):
        self.token = token
        self.verbose = verbose
        self.calls = 0

    def log(self, msg: str) -> None:
        if self.verbose:
            print(msg, file=sys.stderr)

    def get(self, path: str, params: dict | None = None):
        url = path if path.startswith("http") else API + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        for attempt in range(4):
            req = urllib.request.Request(url, headers={
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": USER_AGENT,
                **({"Authorization": f"Bearer {self.token}"} if self.token else {}),
            })
            try:
                self.calls += 1
                with urllib.request.urlopen(req, timeout=30) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                if e.code == 401 and self.token:
                    self.log("! Token rejected (401) — continuing without a token.")
                    self.token = None
                    continue
                if e.code in (403, 429):
                    body = e.read().decode("utf-8", "replace").lower()
                    if e.code == 403 and "rate limit" not in body and \
                            e.headers.get("X-RateLimit-Remaining") != "0" and not e.headers.get("Retry-After"):
                        self.log(f"! access denied (403) for {path} — skipping")
                        return None
                    wait = self._rate_limit_wait(e.headers)
                    if wait is not None and wait <= 90 and attempt < 3:
                        self.log(f"… rate limited, waiting {wait}s")
                        time.sleep(wait)
                        continue
                    raise RateLimited(f"GitHub rate limit hit on {path}") from e
                if e.code == 404:
                    return None
                if e.code == 422:  # bad search query
                    self.log(f"! GitHub rejected query ({e.code}): {url}")
                    return None
                if attempt < 3 and e.code >= 500:
                    time.sleep(2 ** attempt)
                    continue
                raise
            except urllib.error.URLError:
                if attempt < 3:
                    time.sleep(2 ** attempt)
                    continue
                raise
        return None

    @staticmethod
    def _rate_limit_wait(headers) -> int | None:
        if headers.get("Retry-After"):
            return int(headers["Retry-After"]) + 1
        reset = headers.get("X-RateLimit-Reset")
        if headers.get("X-RateLimit-Remaining") == "0" and reset:
            return max(1, int(reset) - int(time.time()) + 1)
        return 60  # secondary rate limit: GitHub asks for ~1 minute


class RateLimited(RuntimeError):
    pass


def find_token() -> str | None:
    for var in ("GITHUB_TOKEN", "GH_TOKEN"):
        if os.environ.get(var):
            return os.environ[var].strip()
    try:
        out = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=10)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return None


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def parse_time(s: str | None) -> datetime | None:
    if not s:
        return None
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def days_ago(s: str | None, now: datetime) -> float:
    t = parse_time(s)
    return (now - t).total_seconds() / 86400 if t else 9999.0


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def label_names(issue: dict) -> list[str]:
    return [(l.get("name") or "").lower() for l in issue.get("labels", [])]


def repo_full_name(issue: dict) -> str:
    return issue["repository_url"].split("/repos/", 1)[1]


# --------------------------------------------------------------------------- #
# Scoring model (pure functions — unit tested in tests/)
# --------------------------------------------------------------------------- #
def score_complexity(issue: dict) -> tuple[float, list[str]]:
    """1 = trivial, 5 = hard. Lower is easier to start."""
    labels = set(label_names(issue))
    text = f"{issue.get('title', '')}\n{issue.get('body') or ''}"
    body = issue.get("body") or ""
    score, why = 3.0, []

    easy = labels & EASY_LABELS
    if easy:
        score -= min(2, len(easy))
        why.append(f"labelled easy ({', '.join(sorted(easy))})")
    hard = labels & HARD_LABELS
    if hard:
        score += min(2, len(hard))
        why.append(f"labelled larger ({', '.join(sorted(hard))})")
    if EASY_TEXT.search(text):
        score -= 0.5
        why.append("small, well-defined change")
    if HARD_TEXT.search(text):
        score += 1
        why.append("touches tricky areas (refactor/concurrency/migration)")
    if SCOPE_HINT.search(body):
        score -= 0.5
        why.append("issue points to concrete files/repro")
    if len(body.strip()) < 80:
        score += 0.5
        why.append("short description — ask maintainers for detail")
    elif len(body) > 4000:
        score += 0.5
        why.append("long, involved description")
    return clamp(round(score * 2) / 2, 1, 5), why


def score_impact(issue: dict, repo: dict) -> tuple[float, list[str]]:
    """0–10. How much your fix matters (repo reach × kind of change)."""
    labels = set(label_names(issue))
    stars = repo.get("stargazers_count", 0)
    why = []
    reach = clamp((math.log10(max(stars, 1)) - 2) * 2, 0, 6)  # 100★→0, 1k→2, 10k→4, 100k→6
    score = reach
    why.append(f"{stars:,}★ project")
    hi = labels & HIGH_IMPACT_LABELS
    if hi:
        score += 2.5
        why.append(f"fixes a real problem ({', '.join(sorted(hi))})")
    elif labels & MEDIUM_IMPACT_LABELS:
        score += 1.5
        why.append("improves features/tests/DX")
    elif labels & DOCS_LABELS:
        score += 0.5
        why.append("docs change — lower impact, great first step")
    reactions = (issue.get("reactions") or {}).get("total_count", 0)
    if reactions >= 3:
        score += min(1.5, math.log2(reactions) / 2)
        why.append(f"{reactions} users upvoted it")
    return clamp(round(score, 1), 0, 10), why


def score_priority(issue: dict, now: datetime) -> tuple[float, list[str]]:
    """0–10. How much maintainers want this done soon."""
    labels = " ".join(label_names(issue))
    score, why = 2.0, []
    if re.search(r"priorit|\bp\d\b|critical|urgent|blocker", labels):
        if PRIORITY_HIGH.search(labels):
            score += 5
            why.append("marked high priority")
        elif PRIORITY_MED.search(labels):
            score += 3
            why.append("marked medium priority")
    if re.search(r"\b(bug|regression|crash|security)\b", labels):
        score += 1.5
    if issue.get("milestone"):
        score += 1.5
        why.append(f"on milestone “{issue['milestone'].get('title', '')}”")
    age = days_ago(issue.get("created_at"), now)
    if age <= 7:
        score += 1.5
        why.append("opened this week")
    elif age <= 14:
        score += 0.75
    return clamp(round(score, 1), 0, 10), why


def score_health(repo: dict, community: dict | None, now: datetime) -> tuple[float, list[str]]:
    """0–10. Will your PR actually get reviewed and merged?"""
    score, why = 0.0, []
    idle = days_ago(repo.get("pushed_at"), now)
    if idle <= 7:
        score += 4
        why.append("pushed to this week")
    elif idle <= 30:
        score += 3
    elif idle <= 90:
        score += 1
    files = (community or {}).get("files") or {}
    if files.get("contributing"):
        score += 2
        why.append("has CONTRIBUTING guide")
    if files.get("code_of_conduct"):
        score += 1
    if repo.get("license"):
        score += 1
    hp = (community or {}).get("health_percentage")
    if hp is not None:
        score += 2 * hp / 100
    return clamp(round(score, 1), 0, 10), why


def normalise_weights(w: dict | None) -> dict:
    base = dict(DEFAULTS["weights"])
    base.update({k: float(v) for k, v in (w or {}).items() if k in base})
    total = sum(max(0.0, v) for v in base.values()) or 1.0
    return {k: max(0.0, v) / total for k, v in base.items()}


def overall(impact: float, complexity: float, priority: float, health: float,
            availability: float, weights: dict | None = None) -> int:
    w = normalise_weights(weights)
    ease = 10 - (complexity - 1) * 2.5  # complexity 1→10, 5→0
    raw = w["impact"] * impact + w["ease"] * ease + w["priority"] * priority + w["health"] * health
    return int(round(clamp(raw * 10 * availability, 0, 100)))


def claim_status(comments: list[dict], now: datetime, stale_days: int = 14) -> tuple[str, str]:
    """Returns (status, note). status ∈ open | stale-claim | claimed | has-pr."""
    latest_claim = None
    for c in comments:
        body = c.get("body") or ""
        if PR_LINK.search(body):
            return "has-pr", f"@{c['user']['login']} linked a PR"
        if CLAIM_TEXT.search(body):
            latest_claim = c
    if not latest_claim:
        return "open", "nobody has claimed it"
    age = days_ago(latest_claim.get("created_at"), now)
    who = latest_claim["user"]["login"]
    if age > stale_days:
        return "stale-claim", f"@{who} asked {int(age)}d ago with no PR — politely ask if it's still taken"
    return "claimed", f"@{who} asked to work on it {int(age)}d ago"


AVAILABILITY = {"open": 1.0, "stale-claim": 0.75, "claimed": 0.15, "has-pr": 0.0}


def complexity_word(c: float) -> str:
    return {1: "Trivial", 1.5: "Trivial", 2: "Easy", 2.5: "Easy", 3: "Moderate",
            3.5: "Moderate", 4: "Challenging", 4.5: "Hard", 5: "Hard"}.get(c, "Moderate")


def priority_word(p: float) -> str:
    return "High" if p >= 6.5 else "Medium" if p >= 4 else "Low"


def estimate_effort(c: float) -> str:
    return {1: "< 1 hour", 1.5: "~1 hour", 2: "1–3 hours", 2.5: "half a day", 3: "~1 day",
            3.5: "1–2 days", 4: "2–4 days", 4.5: "~1 week", 5: "1 week+"}.get(c, "~1 day")


# --------------------------------------------------------------------------- #
# Pipeline
# --------------------------------------------------------------------------- #
def build_queries(cfg: dict, since: str) -> list[tuple[str, str]]:
    """Returns [(log_tag, github_search_query)] for the configured scope."""
    base = (f'is:issue is:open no:assignee archived:false -linked:pr '
            f'comments:<={cfg["max_comments"]} created:>={since}')
    kw = " ".join(f'"{k}"' if " " in k else k for k in cfg.get("keywords") or [])
    if kw:
        base += f" {kw} in:title,body"
    labels = cfg["labels"] or [None]
    out = []
    if cfg.get("repos"):  # watchlist mode
        scopes = [(r, f"repo:{r}") for r in cfg["repos"]]
    elif cfg.get("orgs"):
        langs = cfg["languages"] or [None]
        scopes = [(f"{o}" + (f"/{l}" if l else ""), f"org:{o}" + (f" language:{l}" if l else ""))
                  for o in cfg["orgs"] for l in langs]
    else:
        scopes = [(l, f"language:{l}") for l in cfg["languages"]] or [("any", "")]
    for tag, scope in scopes:
        for label in labels:
            lab = f'label:"{label}" ' if label else ""
            out.append((f"{tag} · {label or 'any label'}", f"{lab}{base} {scope}".strip()))
    return out


def search_issues(gh: GitHub, cfg: dict, now: datetime) -> list[dict]:
    since = (now - timedelta(days=cfg["days"])).strftime("%Y-%m-%d")
    pause = 2.2 if gh.token else 6.5  # stay under search limits (30/min auth, 10/min anon)
    seen, results = set(), []
    for tag, q in build_queries(cfg, since):
        gh.log(f"🔎 {tag}")
        try:
            params = {"q": q, "per_page": 100, "sort": "created", "order": "desc"}
            data = gh.get("/search/issues", params)
            if data is None and " org:" in f" {q}":  # personal account, not an org
                params["q"] = q.replace("org:", "user:", 1)
                data = gh.get("/search/issues", params)
        except RateLimited as e:
            gh.log(f"! {e}; using what we have")
            return results
        for it in (data or {}).get("items", []):
            if "pull_request" in it or it["html_url"] in seen:
                continue
            seen.add(it["html_url"])
            it["_language"] = tag.split(" ·")[0]
            results.append(it)
        time.sleep(pause)
    return results


def label_filter(issue: dict, cfg: dict) -> bool:
    """True if the issue passes exclude_labels / require_labels_any."""
    names = set(label_names(issue))
    if names & {l.lower() for l in cfg.get("exclude_labels") or []}:
        return False
    req = {l.lower() for l in cfg.get("require_labels_any") or []}
    return not req or bool(names & req)


def sort_key(cfg: dict):
    mode = cfg.get("sort", "score")
    if mode == "impact":
        return lambda s: (-s["impact"], -s["score"])
    if mode == "easiest":
        return lambda s: (s["complexity"], -s["score"])
    if mode == "priority":
        return lambda s: (-s["priority"], -s["score"])
    if mode == "newest":
        return lambda s: (-(parse_time(s["issue"].get("created_at")) or datetime.min.replace(
            tzinfo=timezone.utc)).timestamp(), -s["score"])
    return lambda s: -s["score"]


def run(cfg: dict, gh: GitHub, seen_urls: set[str]) -> list[dict]:
    now = datetime.now(timezone.utc)
    weights = cfg.get("weights")
    issues = search_issues(gh, cfg, now)
    gh.log(f"• {len(issues)} candidate issues found")

    excl_repos = {r.lower() for r in cfg["exclude_repos"]}
    excl_owners = {o.lower() for o in cfg["exclude_owners"]}
    issues = [i for i in issues if i["html_url"] not in seen_urls
              and repo_full_name(i).lower() not in excl_repos
              and repo_full_name(i).split("/")[0].lower() not in excl_owners
              and label_filter(i, cfg)]

    # Look up each repo once. Repos with more candidate issues first.
    by_repo: dict[str, list[dict]] = {}
    for i in issues:
        by_repo.setdefault(repo_full_name(i), []).append(i)
    repo_names = sorted(by_repo, key=lambda r: -len(by_repo[r]))[: cfg["max_repos"]]

    watchlist = bool(cfg.get("repos"))
    repos, keep = {}, []
    for name in repo_names:
        try:
            repo = gh.get(f"/repos/{name}")
        except RateLimited:
            gh.log("! Core API rate limit reached — set GITHUB_TOKEN for fuller results")
            break
        if not repo or repo.get("archived") or repo.get("disabled"):
            continue
        stars = repo.get("stargazers_count", 0)
        if not watchlist:  # you chose watchlist repos yourself — don't second-guess them
            if repo.get("fork") or stars < cfg["min_stars"]:
                continue
            if cfg.get("max_stars") and stars > cfg["max_stars"]:
                continue
            if days_ago(repo.get("pushed_at"), now) > cfg["max_repo_idle_days"]:
                continue
        if cfg["topics"] and not {t.lower() for t in cfg["topics"]} & set(repo.get("topics", [])):
            continue
        repos[name] = repo
        keep.extend(by_repo[name])
    gh.log(f"• {len(keep)} issues in {len(repos)} healthy repos")

    community: dict[str, dict | None] = {}
    scored = []
    for issue in keep:
        repo = repos[repo_full_name(issue)]
        cx, cx_why = score_complexity(issue)
        im, im_why = score_impact(issue, repo)
        pr, pr_why = score_priority(issue, now)
        if cx > cfg["max_complexity"] or im < cfg["min_impact"]:
            continue
        scored.append({"issue": issue, "repo": repo, "complexity": cx, "impact": im,
                       "priority": pr, "why": im_why + pr_why + cx_why})

    # Rank provisionally, then spend API calls only on the most promising.
    scored.sort(key=lambda s: -overall(s["impact"], s["complexity"], s["priority"], 5, 1, weights))
    shortlist = scored[: max(cfg["top"] * 3, 15)]
    final = []
    for s in shortlist:
        name = repo_full_name(s["issue"])
        try:
            if name not in community:
                community[name] = gh.get(f"/repos/{name}/community/profile")
            comments = []
            if s["issue"].get("comments", 0) > 0:
                comments = gh.get(s["issue"]["comments_url"], {"per_page": 50}) or []
        except RateLimited:
            gh.log("! Rate limit reached while checking comments — stopping early")
            break
        contributing = (((community[name] or {}).get("files") or {}).get("contributing") or {}).get("html_url")
        if cfg["require_contributing"] and not contributing:
            continue
        status, note = claim_status(comments, now, cfg["stale_claim_days"])
        if status in ("claimed", "has-pr") and not cfg["include_claimed"]:
            continue
        he, he_why = score_health(s["repo"], community[name], now)
        s.update(health=he, status=status, status_note=note, contributing=contributing,
                 score=overall(s["impact"], s["complexity"], s["priority"], he,
                               AVAILABILITY[status], weights),
                 why=s["why"] + he_why)
        if s["score"] < cfg["min_score"]:
            continue
        final.append(s)

    final.sort(key=sort_key(cfg))
    # Variety: limit issues from the same repo.
    per_repo, picked = {}, []
    for s in final:
        n = repo_full_name(s["issue"])
        if per_repo.get(n, 0) >= cfg["per_repo_limit"]:
            continue
        per_repo[n] = per_repo.get(n, 0) + 1
        picked.append(s)
        if len(picked) >= cfg["top"]:
            break
    return picked


# --------------------------------------------------------------------------- #
# Output
# --------------------------------------------------------------------------- #
def to_record(s: dict) -> dict:
    i, r = s["issue"], s["repo"]
    return {
        "score": s["score"],
        "title": i["title"],
        "url": i["html_url"],
        "repo": r["full_name"],
        "repo_url": r["html_url"],
        "repo_description": r.get("description"),
        "stars": r.get("stargazers_count"),
        "language": r.get("language") or i.get("_language"),
        "labels": [l["name"] for l in i.get("labels", [])],
        "created_at": i.get("created_at"),
        "comments": i.get("comments", 0),
        "impact": s["impact"],
        "complexity": s["complexity"],
        "complexity_label": complexity_word(s["complexity"]),
        "effort_estimate": estimate_effort(s["complexity"]),
        "priority": s["priority"],
        "priority_label": priority_word(s["priority"]),
        "repo_health": s["health"],
        "status": s["status"],
        "status_note": s["status_note"],
        "contributing_url": s.get("contributing"),
        "reasons": s["why"],
    }


def describe_scope(cfg: dict) -> str:
    if cfg.get("repos"):
        where = f"watchlist: **{', '.join(cfg['repos'])}**"
    elif cfg.get("orgs"):
        where = f"orgs: **{', '.join(cfg['orgs'])}**"
        if cfg["languages"]:
            where += f" · languages: {', '.join(cfg['languages'])}"
    else:
        where = f"languages: **{', '.join(cfg['languages']) or 'any'}**"
    bits = [where, f"labels: {', '.join(cfg['labels']) or 'any'}"]
    if cfg.get("preset"):
        bits.insert(0, f"preset: **{cfg['preset']}**")
    if cfg.get("keywords"):
        bits.append(f"keywords: {', '.join(cfg['keywords'])}")
    stars = f"≥ {cfg['min_stars']}★" + (f" and ≤ {cfg['max_stars']}★" if cfg.get("max_stars") else "")
    bits += [f"repos {stars}", f"opened in last {cfg['days']} days", f"sorted by {cfg['sort']}"]
    return " · ".join(bits)


def render_markdown(records: list[dict], cfg: dict, when: datetime) -> str:
    out = [f"# 🎯 Open-source issue picks — {when:%Y-%m-%d}", "", describe_scope(cfg), ""]
    if not records:
        out.append("_No matching issues today. Try more languages or labels, a lower `min_stars`, "
                   "more `days`, or a looser preset._")
        return "\n".join(out) + "\n"
    out += ["| # | Score | Issue | Repo | Impact | Complexity | Priority | Health |",
            "|---|---|---|---|---|---|---|---|"]
    for n, r in enumerate(records, 1):
        title = r["title"].replace("|", "\\|")
        if len(title) > 60:
            title = title[:57] + "…"
        out.append(f"| {n} | **{r['score']}** | [{title}]({r['url']}) | {r['repo']} ({r['stars']:,}★) | "
                   f"{r['impact']}/10 | {r['complexity_label']} | {r['priority_label']} | {r['repo_health']}/10 |")
    out.append("")
    for n, r in enumerate(records, 1):
        out += [
            f"## {n}. {r['title']}",
            "",
            f"**{r['repo']}** · {r['stars']:,}★ · {r['language']} · score **{r['score']}/100**  ",
            f"{r['url']}",
            "",
            f"- **Impact:** {r['impact']}/10",
            f"- **Complexity:** {r['complexity']}/5 ({r['complexity_label']}, about {r['effort_estimate']})",
            f"- **Priority:** {r['priority_label']} ({r['priority']}/10)",
            f"- **Repo health:** {r['repo_health']}/10",
            f"- **Status:** {r['status']} — {r['status_note']}",
            f"- **Labels:** {', '.join(r['labels']) or '—'}",
            f"- **Contributing guide:** {r['contributing_url'] or 'none found — follow the general playbook'}",
            f"- **Why it's a good pick:** {'; '.join(r['reasons'])}",
            "",
        ]
    out += ["---",
            "Next step: pick one and ask Claude _“help me contribute to #N”_ (with the oss-issue-scout skill), "
            "or follow `skills/oss-issue-scout/references/contribution-playbook.md`."]
    return "\n".join(out) + "\n"


CSV_FIELDS = ["score", "title", "url", "repo", "stars", "language", "impact", "complexity",
              "complexity_label", "effort_estimate", "priority_label", "repo_health", "status",
              "labels", "contributing_url", "created_at"]


def render_csv(records: list[dict]) -> str:
    import csv
    import io
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CSV_FIELDS, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for r in records:
        w.writerow({**r, "labels": "; ".join(r["labels"])})
    return buf.getvalue()


def render_digest(records: list[dict], when: datetime, limit: int = 1900) -> str:
    """Short plain-text summary for chat webhooks (Discord limit is 2000 chars)."""
    lines = [f"🎯 Open-source issue picks — {when:%Y-%m-%d}"]
    if not records:
        lines.append("No matching issues today.")
    for n, r in enumerate(records, 1):
        line = (f"{n}. [{r['score']}] {r['title'][:80]} — {r['repo']} ({r['stars']:,}★) · "
                f"{r['complexity_label']} · impact {r['impact']}/10\n   <{r['url']}>")
        if sum(len(x) + 1 for x in lines) + len(line) > limit:
            lines.append(f"…and {len(records) - n + 1} more")
            break
        lines.append(line)
    return "\n".join(lines)


def notify(url: str, records: list[dict], when: datetime, log=print) -> bool:
    """Post picks to a Discord, Slack or generic JSON webhook."""
    text = render_digest(records, when)
    if "discord.com/api/webhooks" in url or "discordapp.com/api/webhooks" in url:
        payload = {"content": text, "flags": 4}  # 4 = suppress link embeds
    elif "hooks.slack.com" in url:
        payload = {"text": text}
    else:
        payload = {"text": text, "date": f"{when:%Y-%m-%d}", "picks": records}
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=20):
            log("• webhook notified")
            return True
    except (urllib.error.URLError, OSError) as e:
        log(f"! webhook failed: {e}")
        return False


def apply_preset(cfg: dict, name: str | None) -> dict:
    if not name:
        return cfg
    if name not in PRESETS:
        sys.exit(f"Unknown preset '{name}'. Choose from: {', '.join(PRESETS)}")
    cfg.update(PRESETS[name])
    cfg["preset"] = name
    return cfg


def load_config(path: str | None) -> dict:
    cfg = dict(DEFAULTS)
    candidates = [path] if path else ["scout.local.json", "scout.json"]
    for p in candidates:
        if p and Path(p).is_file():
            with open(p, encoding="utf-8") as f:
                user = json.load(f)
            unknown = {k for k in user if k not in DEFAULTS and k != "preset"
                       and not k.startswith(("_", "$"))}
            if unknown:
                print(f"! ignoring unknown config keys: {', '.join(sorted(unknown))}", file=sys.stderr)
            apply_preset(cfg, user.get("preset") or None)  # preset first, your keys win
            cfg.update({k: v for k, v in user.items() if k in DEFAULTS})
            print(f"• config: {p}", file=sys.stderr)
            break
        elif path:
            sys.exit(f"Config file not found: {path}")
    return cfg


def _csv_list(s: str) -> list[str]:
    return [x.strip() for x in s.split(",") if x.strip()]


def _weights(s: str) -> dict:
    out = {}
    for part in _csv_list(s):
        k, _, v = part.partition("=")
        if k.strip() not in DEFAULTS["weights"] or not v:
            raise argparse.ArgumentTypeError("use e.g. impact=0.5,ease=0.3,priority=0.1,health=0.1")
        out[k.strip()] = float(v)
    return out


def profile_summary(cfg: dict) -> str:
    parts = []
    if cfg.get("preset"):
        parts.append(f"preset {cfg['preset']}")
    if cfg.get("repos"):
        parts.append("repos " + ", ".join(cfg["repos"]))
    elif cfg.get("orgs"):
        parts.append("orgs " + ", ".join(cfg["orgs"]))
    if cfg.get("languages"):
        parts.append(", ".join(cfg["languages"]))
    if cfg.get("topics"):
        parts.append("topics " + ", ".join(cfg["topics"]))
    if cfg.get("max_complexity", 5) < 5:
        parts.append(f"complexity ≤ {cfg['max_complexity']}")
    if cfg.get("require_labels_any"):
        parts.append("only " + "/".join(cfg["require_labels_any"]))
    parts.append(f"sort {cfg['sort']}")
    parts.append(f"top {cfg['top']}")
    return " · ".join(parts)


def save_profile(cfg: dict, path: str) -> dict:
    """Write only what differs from defaults (+ preset) so presets stay meaningful."""
    base = dict(DEFAULTS)
    if cfg.get("preset"):
        base.update(PRESETS.get(cfg["preset"], {}))
    out = {"_summary": profile_summary(cfg)}
    if cfg.get("preset"):
        out["preset"] = cfg["preset"]
    for k, v in cfg.items():
        if k in DEFAULTS and k != "webhook_url" and v != base.get(k):
            out[k] = v
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="Find simple, unclaimed, impactful open-source issues.",
        epilog="Presets: " + ", ".join(PRESETS) + ".  Settings precedence: defaults < scout.json "
               "(+ its preset) < --preset < other flags.")
    g = ap.add_argument_group("profile")
    g.add_argument("--config", help="JSON profile (default: scout.local.json, then scout.json)")
    g.add_argument("--preset", help=f"one of: {', '.join(PRESETS)}")
    g.add_argument("--list-presets", action="store_true", help="show presets and exit")
    g.add_argument("--print-config", action="store_true", help="show the final settings and exit")
    g.add_argument("--save-profile", metavar="FILE",
                   help="save these settings (e.g. scout.local.json) so next runs reuse them")

    g = ap.add_argument_group("where to look")
    g.add_argument("--languages", type=_csv_list, help="e.g. python,typescript")
    g.add_argument("--orgs", type=_csv_list, help="only these orgs/users, e.g. microsoft,vercel")
    g.add_argument("--repos", type=_csv_list, help="watchlist, e.g. pallets/flask,fastapi/fastapi")
    g.add_argument("--topics", type=_csv_list, help="repo topics to require, e.g. cli,ai")
    g.add_argument("--keywords", type=_csv_list, help="words in issue title/body, e.g. test,docs")
    g.add_argument("--days", type=int, help="only issues opened in the last N days")

    g = ap.add_argument_group("filters")
    g.add_argument("--labels", type=_csv_list, help='e.g. "good first issue,documentation"')
    g.add_argument("--exclude-labels", type=_csv_list)
    g.add_argument("--require-labels", type=_csv_list, dest="require_labels_any",
                   help="keep only issues that also have one of these, e.g. bug")
    g.add_argument("--min-stars", type=int)
    g.add_argument("--max-stars", type=int, help="0 = no limit")
    g.add_argument("--max-complexity", type=float, help="1 (trivial) … 5 (hard)")
    g.add_argument("--min-impact", type=float, help="0 … 10")
    g.add_argument("--min-score", type=int, help="0 … 100")
    g.add_argument("--require-contributing", action="store_true", default=None)
    g.add_argument("--include-claimed", action="store_true", default=None)

    g = ap.add_argument_group("ranking & output")
    g.add_argument("--sort", choices=SORTS)
    g.add_argument("--weights", type=_weights, help="e.g. impact=0.5,ease=0.3,priority=0.1,health=0.1")
    g.add_argument("--top", type=int, help="number of picks")
    g.add_argument("--per-repo", type=int, dest="per_repo_limit", help="max picks per repo")
    g.add_argument("--format", choices=["md", "json", "csv"], default="md", help="stdout format")
    g.add_argument("--out-dir", help="also write <date>.md/.json/.csv and latest.md here")
    g.add_argument("--seen-file", help="remember shown issues so later runs never repeat them")
    g.add_argument("--notify", metavar="WEBHOOK_URL",
                   help="post picks to Discord/Slack/any webhook (or set SCOUT_WEBHOOK_URL)")
    g.add_argument("--quiet", action="store_true", help="no progress messages")
    return ap


CLI_KEYS = ("languages", "orgs", "repos", "topics", "keywords", "days", "labels", "exclude_labels",
            "require_labels_any", "min_stars", "max_stars", "max_complexity", "min_impact",
            "min_score", "require_contributing", "include_claimed", "sort", "weights", "top",
            "per_repo_limit")


def resolve_config(a: argparse.Namespace) -> dict:
    cfg = load_config(a.config)
    apply_preset(cfg, a.preset)
    for key in CLI_KEYS:
        val = getattr(a, key, None)
        if val is not None:
            cfg[key] = val
    if cfg["sort"] not in SORTS:
        sys.exit(f"Unknown sort '{cfg['sort']}'. Choose from: {', '.join(SORTS)}")
    return cfg


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    if a.list_presets:
        for name, p in PRESETS.items():
            print(f"{name:<14} {json.dumps(p)}")
        return 0
    cfg = resolve_config(a)
    if a.save_profile:
        save_profile(cfg, a.save_profile)
        print(f"• profile saved to {a.save_profile}", file=sys.stderr)
    if a.print_config:
        shown = dict(cfg, webhook_url="(set)" if cfg.get("webhook_url") else "")
        print(json.dumps(shown, indent=2))
        return 0

    token = find_token()
    gh = GitHub(token, verbose=not a.quiet)
    if not token:
        gh.log("! No GitHub token found — running anonymously (GitHub allows only 60 calls/hour).\n"
               "  Fix: set GITHUB_TOKEN, or run `gh auth login`. Checking fewer repos this run.")
        cfg["max_repos"] = min(cfg["max_repos"], 25)
        cfg["languages"] = cfg["languages"][:3]

    seen: set[str] = set()
    if a.seen_file and Path(a.seen_file).is_file():
        seen = set(json.loads(Path(a.seen_file).read_text(encoding="utf-8")))

    picks = run(cfg, gh, seen)
    records = [to_record(s) for s in picks]
    now = datetime.now(timezone.utc)
    md = render_markdown(records, cfg, now)

    if a.out_dir:
        d = Path(a.out_dir)
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{now:%Y-%m-%d}.md").write_text(md, encoding="utf-8")
        (d / f"{now:%Y-%m-%d}.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
        (d / f"{now:%Y-%m-%d}.csv").write_text(render_csv(records), encoding="utf-8")
        (d / "latest.md").write_text(md, encoding="utf-8")
        gh.log(f"• wrote {d / f'{now:%Y-%m-%d}.md'} (+ .json, .csv)")
    if a.seen_file:
        seen.update(r["url"] for r in records)
        Path(a.seen_file).parent.mkdir(parents=True, exist_ok=True)
        Path(a.seen_file).write_text(json.dumps(sorted(seen), indent=0), encoding="utf-8")

    webhook = a.notify or os.environ.get("SCOUT_WEBHOOK_URL") or cfg.get("webhook_url")
    if webhook:
        notify(webhook, records, now, log=gh.log)

    if a.format == "json":
        print(json.dumps(records, indent=2))
    elif a.format == "csv":
        print(render_csv(records), end="")
    else:
        print(md)
    gh.log(f"• done — {len(records)} picks, {gh.calls} API calls")
    return 0


if __name__ == "__main__":
    sys.exit(main())
