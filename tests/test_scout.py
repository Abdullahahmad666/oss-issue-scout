"""Offline tests for oss-issue-scout. Run: python -m unittest discover tests"""
import importlib.util
import json
import re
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
    def level(self, **kw):
        c, why = fi.score_complexity(make_issue(1, **kw))
        return fi.difficulty_of(c), c, why

    def test_docs_typo_is_easy(self):
        lvl, c, _ = self.level(labels=["good first issue", "documentation"], title="Fix typo in README",
                               body="There is a typo in `docs/install.md` line 4, 'teh' should be 'the'. " * 3)
        self.assertEqual(lvl, "easy")
        self.assertLessEqual(c, 1.5)

    def test_refactor_is_hard(self):
        lvl, c, _ = self.level(labels=["help wanted", "refactor"], title="Refactor the scheduler to fix a race condition",
                               body="The scheduler has a race condition between workers. " * 6)
        self.assertEqual(lvl, "hard")

    def test_vague_issue_penalised(self):
        _, vague, why = self.level(body="pls fix")
        _, clear, _ = self.level(body="Steps to reproduce: run `cli.py` with an empty file. " * 5)
        self.assertGreater(vague, clear)
        self.assertTrue(any("unclear" in w for w in why))

    def test_bounds(self):
        _, c, _ = self.level(labels=["help wanted", "performance", "refactor"],
                             title="Refactor: make the Windows and Linux renderer faster, it hangs",
                             body="Takes 54 s; get it under 20 s. CUDA benchmark. " * 10)
        self.assertEqual(c, 5)
        _, c, _ = self.level(labels=["good first issue", "documentation"], title="docs: fix typo in README",
                             body="A typo. Takes 15–30 minutes. " * 10)
        self.assertEqual(c, 1)


class DifficultyTests(unittest.TestCase):
    """Each case mirrors a kind of real pick that the old scorer got wrong."""

    def level(self, **kw):
        c, _ = fi.score_complexity(make_issue(1, **kw))
        return fi.difficulty_of(c)

    LONG = "Some context about the problem and where it shows up in the app. " * 5

    def test_performance_work_is_never_easy(self):
        self.assertNotEqual(self.level(labels=["good first issue"], body=self.LONG,
                                       title="Speed challenge: `verify` on 100,000 records takes 54 s; get it under 20 s"),
                            "easy")
        self.assertEqual(self.level(labels=["help wanted"], body=self.LONG,
                                    title="Speed challenge: `verify` on 100,000 records takes 54 s; get it under 20 s"), "hard")

    def test_word_benchmark_alone_is_not_performance_work(self):
        self.assertEqual(self.level(labels=["good first issue"], body="Update the benchmark records with new scores. " * 4,
                                    title="Update existing records for 5 partner benchmarks"), "easy")
        self.assertEqual(self.level(labels=["help wanted"], body="Benchmark it against the old parser. " * 6,
                                    title="Make the parser faster"), "hard")

    def test_gpu_work_is_hard(self):
        self.assertEqual(self.level(labels=["help wanted", "performance"], body=self.LONG,
                                    title="perf(train): add optional FP8 mixed-precision training"), "hard")

    def test_new_client_or_integration_is_not_easy(self):
        self.assertNotEqual(self.level(labels=["good first issue", "help wanted"], body=self.LONG,
                                       title="Add a realtime provider adapter for a new speech API"), "easy")
        self.assertEqual(self.level(labels=["help wanted"], body=self.LONG,
                                    title="Chrome extension client: capture tab audio and show captions"), "hard")

    def test_two_platforms_is_hard(self):
        self.assertEqual(self.level(labels=["help wanted"], body=self.LONG,
                                    title="Allow clicks over overlays on Windows and Linux"), "hard")

    def test_flaky_concurrency_is_hard(self):
        self.assertEqual(self.level(labels=["bug", "help wanted"], body=self.LONG,
                                    title="Flaky on Windows: concurrent cache updates lose entries"), "hard")

    def test_client_server_is_not_an_integration(self):
        lvl = self.level(labels=["good first issue"], body=self.LONG,
                         title="Move video attributes into the client-server namespace")
        self.assertEqual(lvl, "easy")

    def test_try_and_report_is_easy(self):
        self.assertEqual(self.level(labels=["help wanted"], body=self.LONG,
                                    title="Verify key storage on Linux and Windows and report back"), "easy")

    def test_small_bug_with_newcomer_label_is_easy(self):
        self.assertEqual(self.level(labels=["bug", "good first issue"], body=self.LONG,
                                    title="Wire the missing afterSet hook in the calendar view"), "easy")

    def test_help_wanted_ui_work_touching_many_files_is_medium(self):
        body = self.LONG + " ".join(f"`src/ui/part{i}.tsx`" for i in range(8))
        self.assertEqual(self.level(labels=["enhancement", "help wanted"], body=body,
                                    title="Add a contents list to the report tab"), "medium")

    def test_explicit_difficulty_label_wins(self):
        for lab, want in [("difficulty: medium", "medium"), ("size/XS", "easy"), ("Difficulty/Hard", "hard"),
                          ("e-easy", "easy"), ("level: advanced", "hard")]:
            with self.subTest(lab=lab):
                self.assertEqual(self.level(labels=[lab, "good first issue"], body=self.LONG,
                                            title="Refactor everything on Windows and Linux faster"
                                            if want != "hard" else "Fix typo"), want)

    def test_custom_rules(self):
        issue = make_issue(1, labels=["good first issue"], title="Port the Godot scene", body=self.LONG)
        self.assertEqual(fi.difficulty_of(fi.score_complexity(issue)[0]), "easy")
        c, why = fi.score_complexity(issue, {"hard_words": [r"\bgodot\b"]})
        self.assertGreater(c, fi.score_complexity(issue)[0])
        self.assertTrue(any("your hard rule" in w for w in why))
        c, _ = fi.score_complexity(issue, {"hard_labels": ["good first issue"]})
        self.assertEqual(fi.difficulty_of(c), "hard")

    def test_bands_are_configurable(self):
        self.assertEqual(fi.difficulty_of(3.0), "medium")
        self.assertEqual(fi.difficulty_of(3.0, {"difficulty_bands": {"easy": 3, "medium": 4}}), "easy")
        self.assertEqual(fi.difficulty_of(4.5, {"difficulty_bands": {"easy": 2, "medium": 4.5}}), "medium")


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

    def test_thresholds(self):
        cfg = dict(self.cfg, max_complexity=1.5)
        picks = fi.run(cfg, FakeGitHub(self.routes), seen_urls=set())
        self.assertTrue(all(p["complexity"] <= 1.5 for p in picks))
        cfg = dict(self.cfg, min_score=101)
        self.assertEqual(fi.run(cfg, FakeGitHub(self.routes), seen_urls=set()), [])

    def test_difficulty_filter(self):
        picks = fi.run(dict(self.cfg, difficulty=["easy"]), FakeGitHub(self.routes), seen_urls=set())
        self.assertTrue(picks)
        self.assertTrue(all(p["difficulty"] == "easy" for p in picks))
        self.assertEqual(fi.run(dict(self.cfg, difficulty=["hard"]), FakeGitHub(self.routes), seen_urls=set()), [])
        rec = fi.to_record(picks[0])
        self.assertEqual(rec["complexity_label"], "Easy")
        self.assertIn("difficulty_reasons", rec)

    def test_watchlist_skips_star_filter(self):
        cfg = dict(self.cfg, repos=["tiny/spam"], per_repo_limit=10)
        picks = fi.run(cfg, FakeGitHub(self.routes), seen_urls=set())
        self.assertIn("https://github.com/tiny/spam/issues/4", [p["issue"]["html_url"] for p in picks])

    def test_require_contributing(self):
        routes = dict(self.routes)
        routes["/repos/acme/widget/community/profile"] = {"health_percentage": 50, "files": {}}
        cfg = dict(self.cfg, require_contributing=True)
        self.assertEqual(fi.run(cfg, FakeGitHub(routes), seen_urls=set()), [])

    def test_empty_render(self):
        md = fi.render_markdown([], self.cfg, NOW)
        self.assertIn("No matching issues", md)


class QueryTests(unittest.TestCase):
    def cfg(self, **kw):
        return dict(fi.DEFAULTS, **kw)

    def test_language_queries(self):
        qs = fi.build_queries(self.cfg(languages=["go", "rust"], labels=["a", "b"]), "2026-01-01")
        self.assertEqual(len(qs), 4)
        self.assertIn('label:"a"', qs[0][1])
        self.assertIn("language:go", qs[0][1])
        self.assertIn("-linked:pr", qs[0][1])

    def test_repo_watchlist_overrides_languages(self):
        qs = fi.build_queries(self.cfg(repos=["pallets/flask"], languages=["go"], labels=["x"]), "d")
        self.assertEqual(len(qs), 1)
        self.assertIn("repo:pallets/flask", qs[0][1])
        self.assertNotIn("language:", qs[0][1])

    def test_orgs_and_keywords(self):
        qs = fi.build_queries(self.cfg(orgs=["vercel"], languages=["typescript"], labels=["x"],
                                       keywords=["cli", "dark mode"]), "d")
        q = qs[0][1]
        self.assertIn("org:vercel", q)
        self.assertIn("language:typescript", q)
        self.assertIn('cli "dark mode" in:title,body', q)

    def test_no_labels_means_any(self):
        qs = fi.build_queries(self.cfg(languages=["go"], labels=[]), "d")
        self.assertNotIn("label:", qs[0][1])


class FilterSortTests(unittest.TestCase):
    def test_label_filter(self):
        cfg = dict(fi.DEFAULTS, require_labels_any=["bug"])
        self.assertTrue(fi.label_filter(make_issue(1, labels=["good first issue", "Bug"]), cfg))
        self.assertFalse(fi.label_filter(make_issue(1, labels=["good first issue"]), cfg))
        self.assertFalse(fi.label_filter(make_issue(1, labels=["bug", "wontfix"]), cfg))

    def test_weights_change_ranking(self):
        easy_low = (2, 1, 2, 5)   # impact, complexity, priority, health
        hard_high = (9, 4, 2, 5)
        imp = {"impact": 1, "ease": 0, "priority": 0, "health": 0}
        ease = {"impact": 0, "ease": 1, "priority": 0, "health": 0}
        self.assertGreater(fi.overall(*hard_high, 1, imp), fi.overall(*easy_low, 1, imp))
        self.assertGreater(fi.overall(*easy_low, 1, ease), fi.overall(*hard_high, 1, ease))
        self.assertEqual(fi.overall(*easy_low, 1), fi.overall(*easy_low, 1, fi.DEFAULTS["weights"]))

    def test_sort_modes(self):
        a = {"score": 50, "impact": 9, "complexity": 4, "priority": 1, "issue": {"created_at": iso(20)}}
        b = {"score": 70, "impact": 3, "complexity": 1, "priority": 8, "issue": {"created_at": iso(1)}}
        order = lambda mode: [x["score"] for x in sorted([a, b], key=fi.sort_key({"sort": mode}))]
        self.assertEqual(order("score"), [70, 50])
        self.assertEqual(order("impact"), [50, 70])
        self.assertEqual(order("easiest"), [70, 50])
        self.assertEqual(order("newest"), [70, 50])
        self.assertEqual(order("priority"), [70, 50])


class OutputTests(unittest.TestCase):
    rec = {"score": 80, "title": "Fix, the | thing", "url": "https://github.com/a/b/issues/1", "repo": "a/b",
           "stars": 1234, "language": "Python", "impact": 6, "complexity": 2, "complexity_label": "Easy",
           "effort_estimate": "1–3 hours", "priority_label": "Low", "repo_health": 8, "status": "open",
           "labels": ["bug", "good first issue"], "contributing_url": None, "created_at": "x"}

    def test_csv(self):
        out = fi.render_csv([self.rec])
        self.assertTrue(out.startswith("score,title,url"))
        self.assertIn('"Fix, the | thing"', out)
        self.assertIn("bug; good first issue", out)

    def test_digest_respects_limit(self):
        text = fi.render_digest([self.rec] * 50, NOW)
        self.assertLessEqual(len(text), 2000)
        self.assertIn("more", text)

    def test_notify_payloads(self):
        sent = []

        class Resp:
            def __enter__(self): return self
            def __exit__(self, *a): return False

        orig = fi.urllib.request.urlopen
        fi.urllib.request.urlopen = lambda req, timeout=0: sent.append(json.loads(req.data)) or Resp()
        try:
            fi.notify("https://discord.com/api/webhooks/1/x", [self.rec], NOW, log=lambda *_: None)
            fi.notify("https://hooks.slack.com/services/x", [self.rec], NOW, log=lambda *_: None)
            fi.notify("https://example.com/hook", [self.rec], NOW, log=lambda *_: None)
        finally:
            fi.urllib.request.urlopen = orig
        self.assertIn("content", sent[0])
        self.assertIn("text", sent[1])
        self.assertEqual(sent[2]["picks"][0]["repo"], "a/b")


class ReportFileTests(unittest.TestCase):
    def test_several_runs_a_day_keep_separate_reports(self):
        d = tempfile.mkdtemp()
        orig_run, orig_token = fi.run, fi.find_token
        fi.run, fi.find_token = (lambda cfg, gh, seen: []), (lambda: "test")
        try:
            args = ["--config", str(ROOT / "scout.example.json"), "--out-dir", d, "--quiet", "--format", "json"]
            fi.main(args)
            fi.main(args)
        finally:
            fi.run, fi.find_token = orig_run, orig_token
        reports = sorted(p.name for p in Path(d).glob("20*.md"))
        self.assertEqual(len(reports), 2, reports)
        self.assertEqual(sum(bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}\.md", r)) for r in reports), 1, reports)
        self.assertEqual(sum(bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}-\d{4}\.md", r)) for r in reports), 1, reports)
        self.assertTrue((Path(d) / "latest.md").exists())


class ConfigTests(unittest.TestCase):
    def test_example_config_is_valid(self):
        data = json.loads((ROOT / "scout.example.json").read_text(encoding="utf-8"))
        keys = {k for k in data if not k.startswith("_") and k != "preset"}
        self.assertEqual(keys, set(fi.DEFAULTS), "scout.example.json should list every option")

    def test_presets_only_use_known_keys(self):
        for name, p in fi.PRESETS.items():
            self.assertTrue(set(p) <= set(fi.DEFAULTS), name)

    def test_save_profile_round_trip(self):
        d = tempfile.mkdtemp()
        a = fi.build_parser().parse_args(["--config", str(ROOT / "scout.example.json"), "--preset", "docs",
                                          "--languages", "go", "--top", "4"])
        cfg = fi.resolve_config(a)
        saved = fi.save_profile(cfg, f"{d}/p.json")
        self.assertEqual(saved["preset"], "docs")
        self.assertNotIn("require_labels_any", saved, "values that come from the preset aren't duplicated")
        self.assertIn("go", saved["_summary"])
        again = fi.resolve_config(fi.build_parser().parse_args(["--config", f"{d}/p.json"]))
        for k in ("languages", "top", "require_labels_any", "difficulty", "preset"):
            self.assertEqual(again[k], cfg[k], k)

    def test_precedence(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"preset": "beginner", "sort": "impact"}, f)
        a = fi.build_parser().parse_args(["--config", f.name])
        cfg = fi.resolve_config(a)
        self.assertEqual(cfg["difficulty"], ["easy"], "preset from file applies")
        self.assertEqual(cfg["sort"], "impact", "file keys beat the file's preset")
        a = fi.build_parser().parse_args(["--config", f.name, "--preset", "advanced", "--top", "3"])
        cfg = fi.resolve_config(a)
        self.assertEqual(cfg["sort"], "impact")
        self.assertEqual(cfg["min_stars"], 2000, "--preset beats file")
        self.assertEqual(cfg["top"], 3, "flags beat everything")

    def test_difficulty_flag(self):
        a = fi.build_parser().parse_args(["--difficulty", "Easy,medium"])
        self.assertEqual(a.difficulty, ["easy", "medium"])
        with self.assertRaises(SystemExit):
            fi.build_parser().parse_args(["--difficulty", "simple"])

    def test_load_config_overrides(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"languages": ["rust"], "min_stars": 50}, f)
        cfg = fi.load_config(f.name)
        self.assertEqual(cfg["languages"], ["rust"])
        self.assertEqual(cfg["min_stars"], 50)
        self.assertEqual(cfg["top"], fi.DEFAULTS["top"])


if __name__ == "__main__":
    unittest.main()
