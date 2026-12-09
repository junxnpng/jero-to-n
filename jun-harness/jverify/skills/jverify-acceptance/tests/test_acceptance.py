"""jverify-acceptance: the acceptance file format, lock.py and acceptance.py on the sessiond
fixture (git only; no go needed)."""
import contextlib
import copy
import io
import json
import shutil
import sys
import tomllib
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
TESTKIT = SKILL.parents[1] / "testkit"
sys.path.insert(0, str(SKILL / "scripts"))
sys.path.insert(0, str(TESTKIT))

import accfile
import acceptance
import lock as lock_mod
import repo as repo_mod

ID = "CACHE-1"
FILE = f".jverify/acceptance/{ID}.toml"
TEST = "internal/cache/cache_acceptance_test.go"
CACHE = "internal/cache/cache.go"
GOOD = f'''schema = 1
[change]
id = "{ID}"
task = "T-1"
title = "Evict the oldest entry"
type = "bugfix"
[scope]
paths = ["internal/cache/**"]
[interfaces]
public = ["internal/cache: func New(n int) *Cache"]
[tests]
acceptance = ["{TEST}"]
[[items]]
n = 1
criterion = "Put on a full cache evicts the oldest entry."
kind = "behaviour"
checks = [{{ test = "internal/cache:TestAcceptance_EvictsOldest" }}]
[[items]]
n = 2
criterion = "The eviction rule reads well in the docs."
kind = "human"
reason = "Wording."
'''
TEST_CODE = 'package cache\n\nimport "testing"\n\nfunc TestAcceptance_EvictsOldest(t *testing.T) {}\n'


def good():
    return tomllib.loads(GOOD)


class Format(unittest.TestCase):
    def bad(self, data, words, path=FILE):
        with self.assertRaises(accfile.AcceptanceError) as cm:
            accfile.validate(data, path)
        self.assertIn(words, str(cm.exception))

    def test_a_good_file_is_valid(self):
        self.assertEqual([i["n"] for i in accfile.parse(GOOD.encode(), FILE)["items"]], [1, 2])

    def test_what_is_refused(self):
        cases = []
        for edit, words in (
                (lambda d: d["items"][1].pop("reason"), "a human item needs a reason"),
                (lambda d: d["items"][0].update(checks=[{"script": "x"}]), "a check is exactly one of"),
                (lambda d: d["items"][0].update(checks=[{"test": "a:TestA", "suite": "s"}]), "exactly one of"),
                (lambda d: d["items"][0].update(checks=[{"cmd": "go vet"}]), "cmd needs expect_exit"),
                (lambda d: d["items"][0].update(checks=[{"test": "TestA"}]), "is not <package>:<Test>"),
                (lambda d: d["items"][1].update(n=1), "item 1 is there twice"),
                (lambda d: d["change"].update(type="hotfix"), "[change].type must be one of"),
                (lambda d: d["tests"].update(acceptance=["../x_test.go"]), "inside the repository"),
                (lambda d: d["tests"].update(acceptance=["a/./x_test.go"]), "inside the repository"),
                (lambda d: d["tests"].update(acceptance=[".jverify/acceptance/x.go"]), "is in .jverify"),
                (lambda d: d.update(replaces=[{"file": "a_test.go", "action": "move", "reason": "r"}]),
                 "action must be one of"),
                (lambda d: d.update(replaces=[{"file": "a_test.go", "action": "rewrite"}]), "reason is missing"),
                (lambda d: d.update(objections=[{"item": 1, "by": "implementer", "decision": "x", "date": 1}]),
                 "by must be one of"),
                (lambda d: d["tests"].update(acceptance=["a\nb_test.go"]), "inside the repository"),
                (lambda d: d.update(replaces=[{"file": "a\tb_test.go", "action": "delete", "reason": "r"}]),
                 "inside the repository"),
                (lambda d: d.pop("items"), "[[items]] is missing")):
            data = good()
            edit(data)
            cases.append((data, words))
        for data, words in cases:
            with self.subTest(words=words):
                self.bad(data, words)
        self.bad(good(), "differs from the file name", ".jverify/acceptance/OTHER.toml")
        with self.assertRaises(accfile.AcceptanceError):
            accfile.parse(b"schema = = 1", FILE)

    def test_replaces_may_name_only_a_file(self):
        data = good()
        data["replaces"] = [{"file": "a/old_test.go", "action": "delete", "reason": "the old rule"}]
        accfile.validate(data, FILE)
        self.assertEqual(accfile.lock_files(data, FILE), sorted([FILE, TEST, "a/old_test.go"]))

    def test_acceptance_file_paths(self):
        self.assertTrue(accfile.is_acceptance_file(".jverify/acceptance/A-1.toml"))
        self.assertFalse(accfile.is_acceptance_file(".jverify/acceptance/x/A-1.toml"))
        self.assertFalse(accfile.is_acceptance_file("docs/A-1.toml"))

    def test_differences(self):
        lock = {"id": "A", "history": [{"files": {"a": "1", "b": "2"}}]}
        self.assertEqual(accfile.differences(lock, {"a": "1", "b": "3", "c": "4"}),
                         [("b", "differs from the lock"), ("c", "an acceptance-kind file the lock does not cover")])
        self.assertEqual(accfile.differences(lock, {"a": "1", "b": None}),
                         [("b", "a locked file the head does not have")])
        self.assertEqual(accfile.differences({"id": "A", "history": [], "broken": "x"}, {})[0][0],
                         ".jverify/acceptance/A.toml")


class Real(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = repo_mod.Repo(repo_mod.ClassCleanup(cls))
        cls.locks = Path(cls.repo.path, ".git", "jverify", "locks")

    def setUp(self):
        shutil.rmtree(self.locks, True)

    def accept(self, text=GOOD, extra=None, parent=None):
        """The test side's commit: the acceptance file and its test."""
        return self.repo.change({FILE: text, TEST: TEST_CODE, **(extra or {})}, parent=parent)

    def implement(self, files=None, parent=None):
        cache = self.repo.read(CACHE)
        return self.repo.change(files or {CACHE: cache.replace("package cache", "package cache\n\n// Fixed.", 1)},
                                parent=parent or self.repo.git("rev-parse", "HEAD"))

    def lock(self, *args):
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            code = lock_mod.main(["--repo", self.repo.path, "--base", "origin/main", *args])
        return code, err.getvalue()

    def check(self, base="origin/main"):
        with contextlib.redirect_stdout(io.StringIO()):
            code = acceptance.main(["--repo", self.repo.path, "--base", base, "--out", str(self.repo.out)])
        result = json.loads((self.repo.out / "result.json").read_text()) if code != 3 else None
        return code, result

    def status(self, result):
        return {c["id"]: c["status"] for c in result["checks"]}

    def test_tests_locked_before_the_implementation_pass(self):
        self.accept()
        self.assertEqual(self.lock(ID), (0, ""))
        self.implement()
        code, result = self.check()
        self.assertEqual((code, self.status(result)), (0, {"A-0": "pass", "I-7": "pass", "H-1": "pass"}))
        self.assertEqual((result["acceptance"]["lock"], result["acceptance"]["lock_count"]), ("matched", 1))
        self.assertEqual(result["needs_person"], [])

    def test_no_acceptance_file_goes_to_a_person(self):
        self.repo.change({})
        self.implement()
        code, result = self.check()
        self.assertEqual((code, result["status"]), (0, "pass"))
        self.assertEqual([p["rule"] for p in result["needs_person"]], ["A-0"])

    def test_an_acceptance_file_without_a_lock_is_unknown(self):
        self.accept()
        code, result = self.check()
        self.assertEqual((code, self.status(result)["I-7"], result["acceptance"]["lock"]), (2, "unknown", "absent"))

    def test_two_or_an_invalid_acceptance_file_is_unknown(self):
        self.accept(extra={".jverify/acceptance/CACHE-2.toml": GOOD.replace(ID, "CACHE-2")})
        self.assertEqual(self.check()[1]["checks"][0]["status"], "unknown")
        self.accept(GOOD.replace('type = "bugfix"', 'type = "hotfix"'))
        code, result = self.check()
        self.assertEqual((code, self.status(result)), (2, {"A-0": "unknown", "I-7": "unknown", "H-1": "unknown"}))

    def test_an_acceptance_test_changed_after_the_lock_fails(self):
        for alone in (False, True):          # with the implementation, or in its own commit
            with self.subTest(alone=alone):
                self.setUp()
                self.accept()
                self.lock(ID)
                weaker = TEST_CODE.replace("{}", "{ t.Log(1) }")
                if alone:
                    self.implement()
                    self.repo.change({TEST: weaker}, parent=self.repo.git("rev-parse", "HEAD"))
                else:
                    self.implement({TEST: weaker, CACHE: self.repo.read(CACHE) + "\n"})
                code, result = self.check()
                self.assertEqual((code, self.status(result)["I-7"]), (1, "fail"))
                self.assertIn(f"{TEST}: differs from the lock", self.check()[1]["checks"][1]["evidence"])

    def test_a_commit_mixing_acceptance_files_and_code_fails(self):
        self.accept(extra={CACHE: self.repo.read(CACHE) + "\n"})
        self.lock(ID)
        code, result = self.check()
        self.assertEqual((code, self.status(result)), (1, {"A-0": "pass", "I-7": "pass", "H-1": "fail"}))
        self.assertTrue(result["checks"][2]["evidence"][0].endswith(f": {CACHE}"))

    def test_replaces_files_may_be_in_the_acceptance_commit_and_go_to_a_person(self):
        old = "internal/cache/cache_test.go"
        text = GOOD + f'[[replaces]]\nfile = "{old}"\naction = "rewrite"\nreason = "pins the old order"\n'
        self.accept(text, extra={old: self.repo.read(old) + "\n// rewritten\n"})
        self.lock(ID)
        self.implement()
        code, result = self.check()
        self.assertEqual((code, self.status(result)), (0, {"A-0": "pass", "I-7": "pass", "H-1": "pass"}))
        self.assertEqual([p["rule"] for p in result["needs_person"]], ["replaces"])
        self.implement({old: self.repo.read(old) + "\n// by the implementer\n"})
        self.assertEqual(self.status(self.check()[1])["I-7"], "fail")

    def test_an_acceptance_file_of_the_base_cannot_be_changed(self):
        base = self.accept()
        self.repo.change({FILE: GOOD.replace("Wording.", "Tone.")}, parent=base)
        code, result = self.check(base=base)
        self.assertEqual((code, self.status(result)["I-7"]), (1, "fail"))

    def test_a_locked_acceptance_file_left_out_fails(self):
        for how in ("branch",):
            with self.subTest(how=how):
                self.setUp()
                self.repo.git("checkout", "-q", "-B", "feat", self.repo.base)
                self.accept(parent="feat")
                self.repo.git("checkout", "-q", "-B", "feat")
                self.lock(ID)
                if how == "branch":            # the acceptance commit dropped from the branch
                    self.repo.git("checkout", "-q", "-B", "feat", self.repo.base)
                    self.implement(parent="feat")
                    self.repo.git("checkout", "-q", "-B", "feat")
                else:                          # a new acceptance file of the same task, on another branch
                    other = GOOD.replace(ID, "CACHE-9").replace(TEST, "internal/cache/other_acceptance_test.go")
                    self.repo.change({".jverify/acceptance/CACHE-9.toml": other,
                                      "internal/cache/other_acceptance_test.go": TEST_CODE.replace("Evicts", "Other")})
                code, result = self.check()
                self.assertEqual((code, self.status(result)["I-7"]), (1, "fail"))
                self.assertTrue(any(f"left out of the change (lock found by {how})" in e
                                    for e in result["checks"][1]["evidence"]), result["checks"])

    def test_a_locked_acceptance_file_merged_before_is_not_left_out(self):
        self.repo.git("checkout", "-q", "-B", "feat", self.repo.base)
        self.accept(parent="feat")
        self.repo.git("checkout", "-q", "-B", "feat")
        self.lock(ID)                                        # found by the branch feat later
        base = self.repo.git("rev-parse", "HEAD")            # then merged
        other = GOOD.replace(ID, "CACHE-2").replace(TEST, "internal/cache/other_acceptance_test.go")
        self.repo.change({".jverify/acceptance/CACHE-2.toml": other,
                          "internal/cache/other_acceptance_test.go": TEST_CODE.replace("Evicts", "Other")}, parent=base)
        self.repo.git("checkout", "-q", "-B", "feat")        # the next change on the same branch
        self.assertEqual(self.lock("--base", base, "CACHE-2")[0], 0)
        code, result = self.check(base=base)
        self.assertEqual((code, self.status(result)["I-7"]), (0, "pass"), result["checks"])

    def test_a_lock_that_lacks_an_acceptance_test_fails(self):
        self.accept()
        self.lock(ID)
        path = self.locks / f"{ID}.json"
        data = json.loads(path.read_text())
        del data["history"][-1]["files"][TEST]
        path.write_text(json.dumps(data))
        self.implement()
        code, result = self.check()
        self.assertEqual((code, self.status(result)["I-7"]), (1, "fail"))
        self.assertIn(f"{TEST}: an acceptance-kind file the lock does not cover", result["checks"][1]["evidence"])

    def test_an_acceptance_test_with_a_non_ascii_path_passes(self):
        odd = "internal/café/x_acceptance_test.go"
        self.repo.change({FILE: GOOD.replace(TEST, odd), odd: TEST_CODE})
        self.lock(ID)
        self.implement()
        code, result = self.check()
        self.assertEqual((code, self.status(result)), (0, {"A-0": "pass", "I-7": "pass", "H-1": "pass"}),
                         result["checks"])

    def test_a_merge_commit_of_the_change_into_the_base_passes(self):
        self.accept()
        self.lock(ID)
        feature = self.implement()
        self.repo.git("checkout", "-q", "-B", "ci", "origin/main")
        self.repo.git("merge", "-q", "--no-ff", "-m", "Merge", feature)
        code, result = self.check()
        self.assertEqual((code, self.status(result)), (0, {"A-0": "pass", "I-7": "pass", "H-1": "pass"}),
                         result["checks"])

    def test_two_changes_of_one_task_in_parallel_pass(self):
        self.repo.git("checkout", "-q", "-B", "feat", self.repo.base)
        self.accept(parent="feat")
        self.repo.git("checkout", "-q", "-B", "feat")
        self.lock(ID)                                        # CACHE-1 of task T-1, not merged
        other = GOOD.replace(ID, "CACHE-2").replace(TEST, "internal/cache/other_acceptance_test.go")
        self.repo.change({".jverify/acceptance/CACHE-2.toml": other,
                          "internal/cache/other_acceptance_test.go": TEST_CODE.replace("Evicts", "Other")})
        self.lock("CACHE-2")
        self.implement()
        code, result = self.check()
        self.assertEqual((code, self.status(result)["I-7"]), (0, "pass"), result["checks"])

    def test_a_lock_of_another_id_that_cannot_be_read_is_unknown(self):
        self.accept()
        self.lock(ID)
        self.implement()
        (self.locks / "OTHER-1.json").write_text("{")
        code, result = self.check()
        self.assertEqual((code, self.status(result)["I-7"]), (2, "unknown"), result["checks"])

    def test_lock_refuses_what_it_cannot_lock(self):
        self.accept(GOOD.replace('type = "bugfix"', 'type = "hotfix"'))
        self.assertEqual(self.lock(ID)[0], 1)
        self.repo.change({FILE: GOOD})                     # the test file is missing
        self.assertIn("not at", self.lock(ID)[1])
        self.assertIn("is not an acceptance id", self.lock("../x")[1])
        self.assertEqual(self.lock("--commit", "nope", ID)[0], 1)
        on_base = self.accept()
        self.assertIn("already", self.lock("--base", on_base, ID)[1])
        self.assertFalse(self.locks.exists())

    def test_a_second_lock_keeps_the_first_and_a_broken_lock_is_never_written_over(self):
        self.accept()
        self.assertEqual(self.lock(ID)[0], 0)
        self.assertEqual(self.lock(ID)[0], 0)
        self.implement()
        code, result = self.check()
        self.assertEqual((code, result["acceptance"]["lock_count"]), (0, 2))
        self.assertIn("written 2 times", result["notes"][0])
        (self.locks / f"{ID}.json").write_text("{")
        self.assertEqual(self.lock(ID)[0], 1)
        self.assertEqual((self.locks / f"{ID}.json").read_text(), "{")
        self.assertEqual(self.status(self.check()[1])["I-7"], "fail")


class Parts(unittest.TestCase):
    def test_usage_errors_exit_3(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(acceptance.main(["--nope"]), 3)
            self.assertEqual(lock_mod.main([]), 3)

    def test_good_is_not_changed_by_the_tests(self):
        self.assertEqual(copy.deepcopy(good()), tomllib.loads(GOOD))


if __name__ == "__main__":
    unittest.main()
