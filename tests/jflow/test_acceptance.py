"""Acceptance test of the contract (SPEC.md): a whole code job, run through jflow session by a fake
agent tool that knows only what the contract gives a session (its environment, its current folder,
its first message, the jflow command). It passes when every step is recorded, the exit gate finds
every receipt and jflow check finds no problem in the ledger.

The fake tool stands for any company's agent tool; nothing here starts a real one.
"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_jflow import JflowTest  # noqa: E402

TOOL = r'''
import json, os, subprocess, sys, time
args = sys.argv[1:]
message = args[args.index("--") + 1]
step = message.split("STEP=")[1].split()[0]
role, jflow = os.environ["JFLOW_ROLE"], [sys.executable, os.environ["JFLOW"]]

def run(*command, cwd="."):
    result = subprocess.run(list(command), cwd=cwd, capture_output=True, text=True)
    print(" ".join(command[:4]), "->", result.returncode, result.stdout, result.stderr, flush=True)
    if result.returncode:
        sys.exit(1)
    return result.stdout.strip()

def say(*fields):
    run(*jflow, "say", *fields)

if role == "plan":
    with open("out/plan.md", "w") as handle:
        handle.write("# Plan\n\n## Common\nChange app.txt to two.\n\n## Test\ntest_app.sh\n\n## Work\nEdit app.txt.\n")
    say("submitted", "step=plan", "doc=out/plan.md")
elif role == "test":
    with open("repo/test_app.sh", "w") as handle:
        handle.write("grep -q two app.txt\n")
    run(*jflow, "submit", "--step", "test", "--cmd", "sh test_app.sh", "test_app.sh", cwd="repo")
elif role == "work":
    ledger = os.environ["JFLOW_LEDGER"]
    for _ in range(300):  # the tests come from the test session
        if '"tests.locked"' in open(ledger).read():
            break
        time.sleep(0.1)
    with open("repo/app.txt", "w") as handle:
        handle.write("two\n")
    run("git", "add", "-A", cwd="repo")
    run("git", "commit", "--quiet", "-m", "Change app to two", cwd="repo")
    run(*jflow, "submit")
elif role == "review":
    verdict = {"verdict": "approve", "high": 0}
    if step == "work-review":
        verdict.update(commit=run("git", "rev-parse", "HEAD", cwd="repo"), targets=["work"])
    answer = "Verdict: approve\n\n## High\n\n## Low\n\njflow-review: " + json.dumps(verdict) + "\n"
    with open(args[args.index("-o") + 1], "w") as handle:  # read-only: the answer, not a file of its own
        handle.write(answer)
'''


class AcceptanceTest(JflowTest):
    def setUp(self):
        super().setUp()
        self.home = self.tmp / "chief"
        (self.home / "engines").mkdir(parents=True)
        self.ledger = self.home / "ledger.jsonl"
        tool = self.tmp / "tool.py"
        tool.write_text(TOOL)
        py = sys.executable
        (self.home / "engines/any.json").write_text(json.dumps({
            "start": [py, str(tool), "--", "{message}"],
            "readonly_start": [py, str(tool), "-o", "{answer_file}", "--", "{message}"],
            "roles": {}, "max_live": 4}))

    def chief(self, *args):
        result = self.jflow("say", "--ledger", str(self.ledger), "--job", "j1", "--by", "chief", *args)
        self.assertEqual(result.returncode, 0, result.stderr)

    def run_step(self, role, step, wait=True):
        self.chief("step.started", f"step={step}", "round:=1")
        result = self.jflow("session", "start", "--ledger", str(self.ledger), "--job", "j1", "--role", role,
                            "--step", step, "--round", "1", "--message", f"STEP={step} read out/plan.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        if wait:
            return self.wait(step)

    def wait(self, step):
        result = self.jflow("session", "wait", "--ledger", str(self.ledger), "--job", "j1", "--name",
                            f"{step}-r1", "--timeout", "60")
        self.assertEqual(result.returncode, 0, result.stderr)
        done = json.loads(result.stdout)
        log = self.jflow("session", "last", "--ledger", str(self.ledger), "--job", "j1", "--name", f"{step}-r1")
        self.assertEqual(done["rc"], 0, log.stdout)
        return done

    def test_a_whole_job_through_the_contract(self):
        repo = self.clone()
        self.chief("job.added", "flow=code", "type=fix", "exit:=[\"pr\"]", "spec=spec.md",
                   f"folder={repo.parent}", "engine=any", "skip:=[]", "nodes:=[]")
        self.run_step("plan", "plan")
        self.assertEqual(self.run_step("review", "plan-review")["collected"], "out/review-plan-1.md")
        self.run_step("test", "test", wait=False)
        self.run_step("work", "work", wait=False)
        self.wait("test")
        self.wait("work")
        self.assertEqual(self.run_step("review", "work-review")["collected"], "out/review-work-1.md")

        commit = self.git(repo, "rev-parse", "HEAD")
        kinds = [(line["by"], line["kind"]) for line in self.lines() if not line["kind"].startswith("session.")]
        for expected in (("plan", "submitted"), ("review", "review.done"), ("test", "tests.locked"),
                         ("work", "verified"), ("work", "submitted")):
            self.assertIn(expected, kinds)
        work_review = [x for x in self.lines("review.done") if x["step"] == "work-review"]
        self.assertEqual(work_review[0]["commit"], commit)
        self.assertEqual(self.lines("verified")[0]["status"], "pass")
        exit_gate = self.jflow("check-exit", "--exit", "pr", cwd=repo)
        self.assertEqual(exit_gate.returncode, 0, exit_gate.stderr)
        check = self.jflow("check", "--ledger", str(self.ledger))
        self.assertEqual(check.returncode, 0, check.stdout)


if __name__ == "__main__":
    unittest.main()
