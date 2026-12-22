"""Tests for jflow say and jflow check (harness/jflow/jflow_ledger.py)."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_jflow import JflowTest  # noqa: E402


class SayTest(JflowTest):
    def say(self, *args, role=None, cwd=None):
        if role is None:
            self.env.pop("JFLOW_ROLE", None)
        else:
            self.env["JFLOW_ROLE"] = role
        return self.jflow("say", *args, cwd=cwd)

    def chief(self, *args):
        return self.say("--ledger", str(self.ledger), "--job", "j1", "--by", "chief", *args)

    def test_writes_a_checked_line_with_typed_values(self):
        result = self.chief("job.added", "flow=code", "type=fix", "exit:=[\"pr\"]", "spec=spec.md",
                            "folder=/w/j1", "plan_only:=false", "commit=0123456")
        self.assertEqual(result.returncode, 0, result.stderr)
        line, = self.lines()
        self.assertEqual((line["by"], line["job"], line["kind"]), ("chief", "j1", "job.added"))
        self.assertEqual(line["exit"], ["pr"])
        self.assertIs(line["plan_only"], False)
        self.assertEqual(line["commit"], "0123456")  # key=value is always text
        self.assertRegex(line["t"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")

    def test_refuses_a_line_that_breaks_the_table(self):
        cases = {
            ("job.added", "flow=code"): "lacks type",
            ("no.such",): "unknown kind",
            ("review.done", "step=plan-review", "round:=1", "verdict=maybe", "high:=0", "file=x"): "verdict",
            ("verified", "step=work", "commit=a", "status=pass"): "only by the jflow script",
            ("submitted", "step=work"): "step",
            ("step.started", "step=plan", "round:=x"): "not JSON",
            ("step.started", "step=plan", "round:=1", "by=work"): "field by",
            ("step.started", "step=plan", "round=1"): "round must be int",
            ("job.added", "flow=code", "type=fix", "exit=pr", "spec=s", "folder=/w"): "exit must be list",
            ("job.added", "flow=code", "type=fix", "exit:=[]", "spec=s", "folder=/w", "skip=test"): "skip must be list",
            ("nodes.allowed", "nodes:=[]", "sudo=true"): "sudo must be bool",
            ("step.started", "step=plan", "round:=null"): "round must be int",
        }
        for args, why in cases.items():
            with self.subTest(args):
                result = self.chief(*args)
                self.assertEqual(result.returncode, 2)
                self.assertIn(why, result.stderr)
        self.assertEqual(self.lines(), [])

    def test_the_writer_comes_from_the_session(self):
        base = ["--ledger", str(self.ledger), "--job", "j1"]
        result = self.say(*base, "nodes.allowed", "nodes:=[\"gpu2\"]", role="work")
        self.assertEqual(result.returncode, 2)
        self.assertIn("work may not write nodes.allowed", result.stderr)
        result = self.say(*base, "--by", "chief", "step.started", "step=plan", "round:=1", role="work")
        self.assertEqual(result.returncode, 2)
        self.assertIn("JFLOW_ROLE", result.stderr)
        self.assertIn("give --by", self.say(*base, "paused").stderr)
        result = self.say(*base, "question", "n:=1", "to=user", "file=out/question-1.md", role="work")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.lines()[-1]["by"], "work")

    def test_finds_the_job_from_its_folder(self):
        repo = self.clone()
        result = self.say("--by", "plan", "submitted", "step=plan", "doc=out/plan.md", cwd=repo.parent)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.lines()[-1]["job"], "j1")
        self.assertIn("no jflow job here", self.say("--by", "plan", "paused", cwd=self.tmp).stderr)

    def test_a_work_review_must_leave_the_repository_as_it_found_it(self):
        repo = self.clone()
        commit = self.commit(repo)
        args = ["--by", "review", "review.done", "step=work-review", "round:=1", "verdict=approve",
                "high:=0", "file=out/review-work-1.md", f"commit={commit}"]
        (repo / "app.txt").write_text("edited by the review\n")
        result = self.say(*args, cwd=repo.parent)
        self.assertEqual(result.returncode, 2)
        self.assertIn("changes in repo/", result.stderr)
        self.git(repo, "checkout", "--", "app.txt")
        self.git(repo, "switch", "--quiet", "--detach", "HEAD~1")
        self.assertIn("HEAD of repo/", self.say(*args, cwd=repo.parent).stderr)
        self.git(repo, "switch", "--quiet", "jflow/j1")
        (repo / "made-by-a-test-run.log").write_text("x\n")  # untracked files do not count
        self.assertEqual(self.say(*args, cwd=repo.parent).returncode, 0)
        short = args[:-1] + [f"commit={commit[:8]}"]
        self.assertEqual(self.say(*short, cwd=repo.parent).returncode, 0)
        self.assertEqual(self.lines("review.done")[-1]["commit"], commit)  # the receipt needs the full sha
        self.assertIn("commit must be text", self.say(*args[:-1], "commit:=1234567", cwd=repo.parent).stderr)
        result = self.say(*args[:-1], cwd=repo.parent)
        self.assertEqual(result.returncode, 2)
        self.assertIn("names the commit", result.stderr)


class CheckTest(JflowTest):
    def test_a_good_ledger_passes(self):
        self.add("job.added", flow="code", type="fix", exit=["pr"], spec="spec.md", folder="/w/j1")
        self.add("submitted", by="work", step="work", commit="a")
        result = self.jflow("check", "--ledger", str(self.ledger))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("2 lines, no problem", result.stdout)

    def test_names_each_bad_line(self):
        self.add("job.added", flow="code")
        self.add("nodes.allowed", by="work", nodes=["gpu2"])
        with open(self.ledger, "a", encoding="utf-8") as handle:
            handle.write("{broken\n")
            handle.write(json.dumps({"t": "x", "job": "j1", "kind": "paused"}) + "\n")
            handle.write(json.dumps({"t": "x", "by": "chief", "job": "j1", "kind": ["paused"]}) + "\n")
        result = self.jflow("check", "--ledger", str(self.ledger))
        self.assertEqual(result.returncode, 1)
        self.assertIn("line 1: job.added lacks type", result.stdout)
        self.assertIn("line 2: work may not write nodes.allowed", result.stdout)
        self.assertIn("line 3: not JSON", result.stdout)
        self.assertIn("line 4: lacks by", result.stdout)
        self.assertIn("line 5: t, by, job and kind must be text", result.stdout)


if __name__ == "__main__":
    unittest.main()
