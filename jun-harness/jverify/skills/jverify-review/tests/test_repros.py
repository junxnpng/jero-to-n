"""repros.py, the step that has a repro written per jreview finding, on the sessiond fixture.
The test plays the subagent: it writes the reply file that repro.md asks for. One test runs
review.py on the saved repro with the real go: without go on PATH it fails, never skips."""
import contextlib
import importlib.util
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


repros = load("repros", SKILL / "scripts" / "repros.py")
review = load("review", SKILL / "scripts" / "review.py")
rt = load("review_tests", Path(__file__).with_name("test_review.py"))
CACHE, NEWEST, finding, repro = rt.CACHE, rt.NEWEST, rt.finding, rt.repro


def reply(**kw):
    return {"role": "repro-writer", **repro(), **kw}


class Steps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = rt.repo_mod.Repo(rt.repo_mod.ClassCleanup(cls))
        cache = cls.repo.read(CACHE)
        cls.head = cls.repo.change({CACHE: cache.replace(*NEWEST)})
        cls.base = cls.repo.git("merge-base", "origin/main", cls.head)
        cls.n = 0

    jreview = rt.Real.jreview

    def run_dir(self, found=None, **kw):
        Steps.n += 1
        return self.jreview([finding("F1")] if found is None else found, name=f"20261207T00000{Steps.n}Z-x", **kw)

    def step(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = repros.main(["--repo", self.repo.path, *map(str, args)])
        return code, out.getvalue() + err.getvalue()

    def write_reply(self, run, fid, data):
        path = Path(run, "repro-writers", f"{fid}.json")
        path.write_text(data if isinstance(data, str) else json.dumps(data))

    def worktrees(self):
        return [line for line in self.repo.git("worktree", "list", "--porcelain").splitlines()
                if line.startswith("worktree ") and "-repro-" in line]

    def test_start_prints_the_whole_prompt_and_adds_a_worktree_of_the_head(self):
        run = self.run_dir()
        code, text = self.step("start", run, "F1")
        self.assertEqual(code, 0, text)
        lines = text.splitlines()
        tree = Path(self.repo.path, ".jreview", "worktrees", f"{run.name}-repro-F1")
        self.assertEqual(lines, [f"Read the file {SKILL / 'repro.md'} from its first line to its last and follow it.",
                                 f"claim: {CACHE}:19: claim of F1", f"repository: {tree}",
                                 f"base: {self.base}", f"reply: {run / 'repro-writers' / 'F1.json'}"])
        self.assertTrue((SKILL / "repro.md").is_file())
        self.assertEqual(self.repo.git("-C", str(tree), "rev-parse", "HEAD"), self.head)
        code, text = self.step("clean", run)
        self.assertEqual((code, self.worktrees()), (0, []), text)

    def test_a_saved_repro_is_run_by_review_and_fails_the_change(self):
        run = self.run_dir()
        self.assertEqual(self.step("start", run, "F1")[0], 0)
        self.write_reply(run, "F1", reply())
        code, text = self.step("save", run, "F1")
        self.assertEqual(code, 0, text)
        saved = json.loads((run / "repros" / "F1.json").read_text())
        self.assertEqual(saved, repro())                       # role dropped, nothing added
        self.assertEqual(self.worktrees(), [])
        self.assertIn("F1 has-repro", self.step("list", run)[1])
        with contextlib.redirect_stdout(io.StringIO()):
            code = review.main(["--repo", self.repo.path, "--base", "origin/main", "--run", str(run),
                                "--out", str(self.repo.out)])
        result = json.loads((self.repo.out / "result.json").read_text())
        self.assertEqual((code, result["findings"][0]["status"]), (1, "reproduced"), result["checks"])

    def test_a_finding_gets_one_writer(self):
        run = self.run_dir()
        self.assertEqual(self.step("start", run, "F1")[0], 0)
        self.assertEqual(self.step("save", run, "F1")[0], 1)    # the subagent wrote nothing
        self.assertIn("F1 started", self.step("list", run)[1])
        code, text = self.step("start", run, "F1")
        self.assertEqual(code, 1, text)
        self.assertIn("not asked again", text)
        self.assertEqual(self.worktrees(), [])

    def test_a_finding_that_has_a_repro_is_not_started_nor_saved_over(self):
        run = self.run_dir([finding("F1"), finding("F2", repro())], extra={"F1": {"kind": "test"}})
        for fid in ("F1", "F2"):
            self.assertEqual(self.step("start", run, fid)[0], 1, fid)
        Path(run, "repro-writers").mkdir(exist_ok=True)
        for fid in ("F1", "F2"):
            self.write_reply(run, fid, reply())
            self.assertEqual(self.step("save", run, fid)[0], 1, fid)
        self.assertFalse((run / "repros" / "F2.json").exists())
        self.assertEqual(json.loads((run / "repros" / "F1.json").read_text()), {"kind": "test"})
        self.assertEqual(self.worktrees(), [])

    def test_save_refuses_a_reply_that_is_not_a_valid_repro(self):
        bad = {"missing": None,
               "not json": "{",
               "no role": {k: v for k, v in reply().items() if k != "role"},
               "none": {"role": "repro-writer", "none": "the claim does not hold"},
               "command": {"role": "repro-writer", "kind": "cmd", "cmd": "true"},
               "outside": reply(file="../x_test.go", test="..:TestRepro"),
               "other folder": reply(test="internal/audit:TestRepro"),
               "not a test file": reply(file="internal/cache/repro.go"),
               "in the head": reply(file="internal/cache/cache_test.go"),
               "expects a pass": reply(expect="pass")}
        run = self.run_dir([finding(f"F{i}") for i in range(1, len(bad) + 1)])
        for i, (case, data) in enumerate(bad.items(), 1):
            with self.subTest(case=case):
                fid = f"F{i}"
                self.assertEqual(self.step("start", run, fid)[0], 0)
                if data is not None:
                    self.write_reply(run, fid, data)
                code, text = self.step("save", run, fid)
                self.assertEqual(code, 1, text)
                self.assertFalse((run / "repros" / f"{fid}.json").exists())
                if case == "none":
                    self.assertIn(f"no repro for {fid}: the claim does not hold", text)
        self.assertEqual(self.worktrees(), [])

    def test_a_run_it_cannot_use_is_an_error(self):
        good = self.run_dir()
        bad_meta = self.run_dir(head="--output=x")
        short = self.run_dir(head=self.head[:12])              # a name, not the commit jreview saw
        named = self.run_dir(head="HEAD")
        no_findings = self.run_dir()
        (no_findings / "findings.json").unlink()
        for args in (("list", good.parent / "nope"), ("start", good, "F9"), ("start", good, "../F1"),
                     ("list", bad_meta), ("start", short, "F1"), ("start", named, "F1"),
                     ("list", no_findings), ("nope", good)):
            with self.subTest(args=args):
                self.assertEqual(self.step(*args)[0], 3)
        self.assertFalse(Path(self.repo.path, "x").exists())


class Parts(unittest.TestCase):
    def test_write_once_never_writes_over_a_file(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        path = Path(folder, "repros", "F1.json")
        repros.write_once(str(path), {"kind": "test"})
        with self.assertRaises(repros.Refused):
            repros.write_once(str(path), {"kind": "other"})
        self.assertEqual(json.loads(path.read_text()), {"kind": "test"})
        self.assertEqual(sorted(p.name for p in path.parent.iterdir()), ["F1.json"])


if __name__ == "__main__":
    unittest.main()
