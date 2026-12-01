"""Offline tests for oss-issue-scout. Run: python -m unittest discover tests"""
import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "oss-issue-scout" / "scripts" / "find_issues.py"
spec = importlib.util.spec_from_file_location("find_issues", SCRIPT)
fi = importlib.util.module_from_spec(spec)
sys.modules["find_issues"] = fi
spec.loader.exec_module(fi)

NOW = datetime.now(timezone.utc)


def iso(days_back: float) -> str:
    return (NOW - timedelta(days=days_back)).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_issue(n, repo="acme/widget", labels=("good first issue",), body="", title="Fix it",
               comments=0, created=2, reactions=0, milestone=None):
    return {
        "html_url": f"https://github.com/{repo}/issues/{n}",
        "repository_url": f"https://api.github.com/repos/{repo}",
        "comments_url": f"https://api.github.com/repos/{repo}/issues/{n}/comments",
        "title": title, "body": body, "comments": comments, "created_at": iso(created),
        "labels": [{"name": l} for l in labels], "reactions": {"total_count": reactions},
        "milestone": milestone,
    }


def make_repo(name="acme/widget", stars=5000, pushed=1, **kw):
    return {"full_name": name, "html_url": f"https://github.com/{name}", "stargazers_count": stars,
            "pushed_at": iso(pushed), "archived": False, "fork": False, "license": {"key": "mit"},
            "topics": kw.get("topics", []), "language": "Python", "description": "A widget"}


class FakeGitHub(fi.GitHub):
    """Serves canned responses instead of hitting the network."""

    def __init__(self, routes):
        super().__init__(token="test", verbose=False)
        self.routes = routes

    def get(self, path, params=None):
        self.calls += 1
        for key, value in self.routes.items():
            if path.endswith(key):
                return value
        return None


class ComplexityTests(unittest.TestCase):
    def test_docs_typo_is_trivial(self):
        c, _ = fi.score_complexity(make_issue(1, labels=["good first issue", "documentation"],
                                              title="Fix typo in README",
                                              body="There is a typo in `docs/install.md` line 4, 'teh' → 'the'."))
        self.assertLessEqual(c, 1.5)

    def test_refactor_is_hard(self):
        c, _ = fi.score_complexity(make_issue(1, labels=["help wanted", "refactor", "difficulty: hard"],
                                              body="We need to refactor the scheduler to fix a race condition. " * 3))
        self.assertGreaterEqual(c, 4.5)

    def test_vague_issue_penalised(self):
        vague, _ = fi.score_complexity(make_issue(1, body="pls fix"))
        clear, _ = fi.score_complexity(make_issue(2, body="Steps to reproduce:\n1. run `cli.py`\n" + "x" * 100))
        self.assertGreater(vague, clear)

    def test_bounds(self):
        c, _ = fi.score_complexity(make_issue(1, labels=list(fi.HARD_LABELS), body="refactor " * 2000))
        self.assertEqual(c, 5)
        c, _ = fi.score_complexity(make_issue(1, labels=list(fi.EASY_LABELS), body="typo ``` x " * 20))
        self.assertEqual(c, 1)


class ImpactPriorityHealthTests(unittest.TestCase):
    def test_stars_and_bug_raise_impact(self):
        small, _ = fi.score_impact(make_issue(1), make_repo(stars=500))
        big_bug, _ = fi.score_impact(make_issue(1, labels=["bug"]), make_repo(stars=80000))
        self.assertGreater(big_bug, small)
        self.assertLessEqual(big_bug, 10)

    def test_docs_impact_lower_than_bug(self):
        docs, _ = fi.score_impact(make_issue(1, labels=["documentation"]), make_repo())
        bug, _ = fi.score_impact(make_issue(1, labels=["bug"]), make_repo())
        self.assertLess(docs, bug)

    def test_priority_labels(self):
        hi, _ = fi.score_priority(make_issue(1, labels=["priority: high"], created=40), NOW)
        lo, _ = fi.score_priority(make_issue(1, labels=["priority: low"], created=40), NOW)
        self.assertGreater(hi, lo)
        self.assertEqual(fi.priority_word(hi), "High")

    def test_health(self):
        active, _ = fi.score_health(make_repo(pushed=1),
                                    {"health_percentage": 100, "files": {"contributing": {"html_url": "x"},
                                                                         "code_of_conduct": {"html_url": "y"}}}, NOW)
        stale, _ = fi.score_health(make_repo(pushed=200), None, NOW)
        self.assertEqual(active, 10)
        self.assertLess(stale, 3)


class ClaimDetectionTests(unittest.TestCase):
    def c(self, body, days=1, who="dev"):
        return {"body": body, "created_at": iso(days), "user": {"login": who}}

    def test_open(self):
        self.assertEqual(fi.claim_status([self.c("Thanks for reporting!")], NOW)[0], "open")

    def test_recent_claims(self):
        for text in ["Can I work on this?", "I'd like to work on this issue", "/assign",
                     "Please assign this to me", "I'm working on it", "I will take this one"]:
            with self.subTest(text=text):
                self.assertEqual(fi.claim_status([self.c(text)], NOW)[0], "claimed")

    def test_stale_claim(self):
        self.assertEqual(fi.claim_status([self.c("can I take this?", days=30)], NOW)[0], "stale-claim")

    def test_pr_link(self):
        status, _ = fi.claim_status([self.c("Opened https://github.com/acme/widget/pull/42")], NOW)
        self.assertEqual(status, "has-pr")


class PipelineTests(unittest.TestCase):
    def setUp(self):
        issues = [
            make_issue(1, labels=["good first issue", "bug"], title="Crash on empty input",
                       body="Steps to reproduce: run `widget.py` with ''", reactions=5),
            make_issue(2, labels=["good first issue", "documentation"], title="Fix typo in README",
                       body="typo in `README.md`" + " " * 90),
            make_issue(3, labels=["good first issue"], comments=1, title="Add --json flag",
                       body="Would be nice to have a json flag in `cli.py`. " * 3),
            make_issue(4, repo="tiny/spam", title="Add your name"),
            make_issue(5, labels=["good first issue"], comments=1, title="Claimed one",
                       body="something " * 20),
        ]
        self.routes = {
            "/search/issues": {"items": issues},
            "/repos/acme/widget": make_repo(),
            "/repos/tiny/spam": make_repo("tiny/spam", stars=3),
            "/repos/acme/widget/community/profile": {"health_percentage": 85,
                                                     "files": {"contributing": {"html_url": "https://c"}}},
            "/issues/3/comments": [{"body": "Good idea", "created_at": iso(1), "user": {"login": "m"}}],
            "/issues/5/comments": [{"body": "Can I work on this?", "created_at": iso(1),
                                    "user": {"login": "x"}}],
        }
        self.cfg = dict(fi.DEFAULTS, languages=["python"], labels=["good first issue"], top=10)
        fi.time.sleep = lambda *_: None  # don't wait between searches in tests

    def test_end_to_end(self):
        picks = fi.run(self.cfg, FakeGitHub(self.routes), seen_urls=set())
        urls = [p["issue"]["html_url"] for p in picks]
        self.assertNotIn("https://github.com/tiny/spam/issues/4", urls, "low-star repo should be filtered")
        self.assertNotIn("https://github.com/acme/widget/issues/5", urls, "claimed issue should be filtered")
        self.assertLessEqual(len(picks), 2, "max 2 per repo for variety")
        self.assertEqual(picks[0]["issue"]["title"], "Crash on empty input", "bug w/ repro should rank first")
        rec = fi.to_record(picks[0])
        self.assertEqual(rec["contributing_url"], "https://c")
        self.assertTrue(0 <= rec["score"] <= 100)
        md = fi.render_markdown([fi.to_record(p) for p in picks], self.cfg, NOW)
        self.assertIn("Crash on empty input", md)
        self.assertIn("| # | Score |", md)

    def test_seen_issues_not_repeated(self):
        seen = {"https://github.com/acme/widget/issues/1"}
        picks = fi.run(self.cfg, FakeGitHub(self.routes), seen_urls=seen)
        self.assertNotIn("https://github.com/acme/widget/issues/1", [p["issue"]["html_url"] for p in picks])

    def test_include_claimed(self):
        cfg = dict(self.cfg, include_claimed=True, top=10)
        picks = fi.run(cfg, FakeGitHub(self.routes), seen_urls=set())
        statuses = {p["status"] for p in picks}
        self.assertTrue(statuses)  # runs without error

    def test_empty_render(self):
        md = fi.render_markdown([], self.cfg, NOW)
        self.assertIn("No matching issues", md)


class ConfigTests(unittest.TestCase):
    def test_example_config_is_valid(self):
        data = json.loads((ROOT / "scout.example.json").read_text(encoding="utf-8"))
        self.assertTrue(set(data) <= set(fi.DEFAULTS), set(data) - set(fi.DEFAULTS))

    def test_load_config_overrides(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"languages": ["rust"], "min_stars": 50}, f)
        cfg = fi.load_config(f.name)
        self.assertEqual(cfg["languages"], ["rust"])
        self.assertEqual(cfg["min_stars"], 50)
        self.assertEqual(cfg["top"], fi.DEFAULTS["top"])


if __name__ == "__main__":
    unittest.main()
