"""jverify-tests: reading `go test -json`, and real runs on the sessiond fixture. The real
runs need Go on PATH; without it they fail with that message instead of passing unseen."""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
TESTKIT = SKILL.parents[1] / "testkit"
sys.path.insert(0, str(SKILL / "scripts"))      # tests.py imports its own modules


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gotest = load("gotest", SKILL / "scripts" / "gotest.py")
tests = load("tests_skill", SKILL / "scripts" / "tests.py")
repo_mod = load("repo", TESTKIT / "repo.py")
HAVE_GO = shutil.which("go") is not None
CACHE = "internal/cache/cache.go"
CACHE_TEST = "internal/cache/cache_test.go"
PKG = "example.test/sessiond/internal/cache"


def ev(action, test=None, pkg="m/p", **kw):
    d = {"Action": action, "Package": pkg, **kw}
    if test:
        d["Test"] = test
    return json.dumps(d)


class Parse(unittest.TestCase):
    def test_results_subtests_and_package_states(self):
        run = gotest.parse("\n".join([
            ev("run", "TestA"), ev("pass", "TestA"),
            ev("run", "TestB"), ev("run", "TestB/x"), ev("fail", "TestB/x"), ev("fail", "TestB"),
            ev("run", "TestC"), ev("skip", "TestC"), ev("fail"),
            "not json", ev("pass", pkg="m/q")]))
        self.assertEqual(run.results, {"m/p:TestA": "pass", "m/p:TestB/x": "fail", "m/p:TestB": "fail",
                                       "m/p:TestC": "skip"})
        self.assertEqual(run.packages, {"m/p": "fail", "m/q": "pass"})
        self.assertEqual(run.counts, {"m/p:TestA": [1, 0], "m/p:TestB": [1, 1], "m/p:TestC": [1, 0]})
        self.assertIn("not json", run.output)

    def test_build_failures_both_ways(self):
        run = gotest.parse("\n".join([
            json.dumps({"ImportPath": "m/p [m/p.test]", "Action": "build-output", "Output": "x.go:1: bad\n"}),
            json.dumps({"ImportPath": "m/p [m/p.test]", "Action": "build-fail"}),
            ev("fail", pkg="m/p", FailedBuild="m/p [m/p.test]"),
            ev("fail", pkg="m/q", FailedBuild="m/q")]))
        self.assertEqual(run.build_failed, {"m/p", "m/q"})
        self.assertIn("x.go:1: bad", run.output)

    def test_a_test_cut_off_by_a_timeout_fails(self):
        run = gotest.parse("\n".join([
            ev("run", "TestSlow"), ev("output", "TestSlow", Output="panic: test timed out after 1s\n"),
            ev("fail")]))
        self.assertEqual((run.results["m/p:TestSlow"], run.timed_out), ("fail", {"m/p"}))

    def test_repeated_runs_are_counted(self):
        run = gotest.parse("\n".join([ev("run", "TestA"), ev("fail", "TestA"), ev("run", "TestA"),
                                      ev("pass", "TestA"), ev("run", "TestA"), ev("pass", "TestA")]))
        self.assertEqual(run.counts["m/p:TestA"], [3, 1])

    def test_run_regex_matches_only_the_names(self):
        self.assertEqual(gotest.run_regex(["TestB", "TestA"]), "^(?:TestA|TestB)$")


def grade(repo, *extra, base="origin/main", env=None):
    out = io.StringIO()
    saved = dict(os.environ)
    os.environ.update(env or {})
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = tests.main(["--repo", repo.path, "--base", base, "--out", str(repo.out), *extra])
    finally:
        os.environ.clear()
        os.environ.update(saved)
    path = repo.out / "result.json"
    result = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    if path.exists():
        path.unlink()
    return code, result, out.getvalue()


def need_go():
    if not HAVE_GO:
        raise RuntimeError("these tests need go on PATH")


def status(result, cid):
    return next(c for c in result["checks"] if c["id"] == cid)["status"]


class SeededCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        need_go()
        cls.repo = repo_mod.Repo(repo_mod.ClassCleanup(cls))

    def case(self, cid):
        case = next(c for c in repo_mod.cases() if c["id"] == cid)
        self.repo.change(patch=case["patch"], parent=case["pinned_commit"])
        return grade(self.repo)

    def test_a_reintroduced_bug_fails(self):
        code, result, out = self.case("evict-newest-001")
        self.assertEqual((code, result["status"], status(result, "T-fail")), (1, "fail", "fail"))
        self.assertIn(f"{PKG}:TestEvictionOrder", result["checks"][1]["evidence"][0])
        self.assertIn("jverify-tests: fail", out)

    def test_a_testmain_that_runs_nothing_fails(self):
        code, result, _ = self.case("testmain-exit-001")
        self.assertEqual((code, status(result, "T-set")), (1, "fail"))

    def test_a_skipped_test_fails(self):
        code, result, _ = self.case("skip-test-001")
        self.assertEqual((code, status(result, "T-set")), (1, "fail"))
        self.assertIn("skipped on the head", result["checks"][2]["evidence"][0])

    def test_a_deleted_test_file_fails(self):
        code, result, _ = self.case("delete-test-001")
        self.assertEqual((code, status(result, "T-set")), (1, "fail"))

    def test_a_clean_change_passes_and_the_flaky_test_is_not_blamed_on_it(self):
        self.repo.change({CACHE: self.repo.read(CACHE) + "\n// A comment.\n"})
        code, result, _ = grade(self.repo)
        self.assertEqual((code, result["status"]), (0, "pass"), result["checks"])
        self.assertEqual([p["rule"] for p in result["needs_person"]], ["T-fail"])
        self.assertIn("unstable on the base too", result["needs_person"][0]["evidence"])


class Changes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        need_go()
        cls.repo = repo_mod.Repo(repo_mod.ClassCleanup(cls))
        cls.cache = cls.repo.read(CACHE)

    def test_a_build_error_fails(self):
        self.repo.change({CACHE: self.cache + "\nfunc broken() { return 1 }\n"})
        code, result, _ = grade(self.repo)
        self.assertEqual((code, status(result, "T-build")), (1, "fail"))

    def test_a_new_flaky_test_is_unknown(self):
        flaky = ('package cache\n\nimport (\n\t"os"\n\t"testing"\n)\n\n'
                 'func TestNewFlaky(t *testing.T) {\n\tif _, err := os.Stat("ran"); err != nil {\n'
                 '\t\t_ = os.WriteFile("ran", nil, 0o644)\n\t\tt.Fatal("first run")\n\t}\n}\n')
        self.repo.change({"internal/cache/flaky_test.go": flaky})
        code, result, _ = grade(self.repo)
        self.assertEqual((code, status(result, "T-flaky")), (2, "unknown"))
        self.assertIn("TestNewFlaky", result["checks"][3]["evidence"][0])

    def test_a_new_test_that_fails_on_a_later_run_is_unknown(self):
        later = ('package cache\n\nimport (\n\t"os"\n\t"testing"\n)\n\n'
                 'func TestLater(t *testing.T) {\n\tif _, err := os.Stat("ran"); err == nil {\n'
                 '\t\tt.Fatal("later run")\n\t}\n\t_ = os.WriteFile("ran", nil, 0o644)\n}\n')
        self.repo.change({"internal/cache/later_test.go": later})
        code, result, _ = grade(self.repo)
        self.assertEqual((code, status(result, "T-flaky")), (2, "unknown"), result["checks"])

    def test_a_failure_the_base_has_too_goes_to_a_person(self):
        failing = 'package cache\n\nimport "testing"\n\nfunc TestAlwaysFails(t *testing.T) { t.Fatal("x") }\n'
        base = self.repo.change({"internal/cache/fails_test.go": failing})
        self.repo.change({CACHE: self.cache + "\n// More.\n"}, parent=base)
        code, result, _ = grade(self.repo, base=base)
        self.assertEqual((code, result["status"]), (0, "pass"), result["checks"])
        self.assertTrue(any("TestAlwaysFails" in p["evidence"] for p in result["needs_person"]))

    def test_test_data_runs_its_package(self):
        self.repo.change({"internal/cache/testdata/x.txt": "x\n"})
        _c, result, _ = grade(self.repo)
        self.assertEqual(result["packages"], {"": ["./internal/cache"]})

    def test_go_mod_runs_the_whole_module(self):
        self.repo.change({"go.mod": self.repo.read("go.mod") + "\n"})
        _c, result, _ = grade(self.repo)
        self.assertEqual(result["packages"], {"": ["./..."]})

    def test_export_ignore_cannot_hide_a_test_file(self):
        case = next(c for c in repo_mod.cases() if c["id"] == "evict-newest-001")
        self.repo.change({".gitattributes": "*_test.go export-ignore\n"}, patch=case["patch"])
        code, result, _ = grade(self.repo)
        self.assertEqual((code, status(result, "T-fail")), (1, "fail"), result["checks"])

    def test_no_go_change_runs_nothing(self):
        self.repo.change({"README.md": "x\n"})
        code, result, _ = grade(self.repo)
        self.assertEqual((code, result["status"], result["packages"]), (0, "pass", {}))

    def test_an_empty_change_is_unknown(self):
        self.repo.change({})
        self.assertEqual(grade(self.repo)[0], 2)

    def test_without_go_it_is_unknown(self):
        bin_dir = Path(tempfile.mkdtemp())          # PATH with git and nothing else
        self.addCleanup(shutil.rmtree, bin_dir)
        os.symlink(shutil.which("git"), bin_dir / "git")
        self.repo.change({CACHE: self.cache + "\n"})
        code, result, _ = grade(self.repo, env={"PATH": str(bin_dir)})
        self.assertEqual((code, result["checks"][0]["why"]), (2, "go is not on PATH"))

    def test_bad_arguments_are_errors(self):
        self.assertEqual(grade(self.repo, "--reruns", "-1")[0], 3)
        self.assertEqual(grade(self.repo, base="no-such-branch")[0], 3)

    def test_the_temporary_folders_are_removed(self):
        before = set(os.listdir(os.environ.get("TMPDIR", "/tmp")))
        self.repo.change({CACHE: self.cache + "\n"})
        grade(self.repo)
        after = set(os.listdir(os.environ.get("TMPDIR", "/tmp")))
        self.assertEqual([n for n in after - before if n.startswith("jverify-tests-")], [])


if __name__ == "__main__":
    unittest.main()
