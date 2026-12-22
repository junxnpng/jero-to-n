"""Tests for jflow session (harness/jflow/jflow_session.py), with a fake engine.

The fake engine is a small script that stands for an agent tool: it records what it was given,
prints a session id the way a tool's JSON output does, and can sleep or answer as a read-only
review. Nothing here starts a real agent tool.
"""
import json
import os
import subprocess
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_jflow import JFLOW, JflowTest  # noqa: E402

FAKE = r'''
import json, os, signal, sys, time
args = sys.argv[1:]
message = args[args.index("--") + 1]
sid = args[args.index("--resume") + 1] if "--resume" in args else "fake-%d" % os.getpid()
print(json.dumps({"type": "init", "session_id": sid}), flush=True)
os.makedirs("out", exist_ok=True)
with open("out/got.jsonl", "a") as handle:
    handle.write(json.dumps({"args": args, "role": os.environ.get("JFLOW_ROLE"),
                             "job": os.environ.get("JFLOW_JOB"), "cwd": os.getcwd(), "pid": os.getpid()}) + "\n")
if "TRAP" in message:
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
if "SLEEP" in message:
    time.sleep(int(message.split("SLEEP=")[1].split()[0]))
if "-o" in args:
    answer = "BAD" if "ANSWER=bad" in message else "approve"
    with open(args[args.index("-o") + 1], "w") as handle:
        if answer == "BAD":
            handle.write("Verdict: approve\n\nno last line\n")
        else:
            handle.write('Verdict: approve\n\n## High\n\n## Low\n- fine\n\n`jflow-review: {"verdict": "approve", "high": 0}`\n\n')
sys.exit(3 if "EXIT3" in message else 0)
'''


class SessionTest(JflowTest):
    def setUp(self):
        super().setUp()
        self.home = self.tmp / "chief"
        (self.home / "engines").mkdir(parents=True)
        self.ledger = self.home / "ledger.jsonl"
        self.fake = self.tmp / "fake.py"
        self.fake.write_text(FAKE)
        self.engine({})
        self.folder = self.work_root / "j1"
        (self.folder / "out").mkdir(parents=True)
        self.add("job.added", flow="research", type="web", exit=["none"], spec="spec.md",
                 folder=str(self.folder), engine="fake")
        self.addCleanup(self.stop_all)

    def stop_all(self):
        """Stop the sessions this test started that still run: only a process whose command line
        holds this test's own status file, so a pid that was reused meanwhile is left alone."""
        for path in self.work_root.glob("*/out/sessions/*.json"):
            try:
                record = json.loads(path.read_text())
                command = subprocess.run(["ps", "-o", "command=", "-p", str(record["pid"])],
                                         capture_output=True, text=True).stdout
                if record["rc"] in command:
                    os.killpg(record["pid"], 9)
            except (OSError, KeyError, ValueError):
                pass
        time.sleep(0.2)

    def engine(self, extra, name="fake"):
        py = sys.executable
        data = {"start": [py, str(self.fake), ["--model", "{model}"], "--", "{message}"],
                "resume": [py, str(self.fake), "--resume", "{session_id}", "--", "{message}"],
                "readonly_start": [py, str(self.fake), "-o", "{answer_file}", "--", "{message}"],
                "readonly_resume": [py, str(self.fake), "-o", "{answer_file}", "--resume", "{session_id}",
                                    "--", "{message}"],
                "session_id": '"session_id": "([^"]+)"',
                "roles": {"plan": {"model": "m-plan"}, "review": {}}, "max_live": 2}
        data.update(extra)
        data = {k: v for k, v in data.items() if v is not None}
        (self.home / "engines" / f"{name}.json").write_text(json.dumps(data))

    def session(self, *args, job="j1"):
        return self.jflow("session", *args[:1], "--ledger", str(self.ledger), *(["--job", job] if job else []),
                          *args[1:])

    def start(self, role="plan", step="plan", message="go", job="j1", rnd="1"):
        return self.session("start", "--role", role, "--step", step, "--round", rnd, "--message", message, job=job)

    def got(self):
        return [json.loads(x) for x in (self.folder / "out/got.jsonl").read_text().splitlines()]

    def test_start_and_wait(self):
        result = self.start()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["name"], "plan-r1")
        result = self.session("wait", "--name", "plan-r1", "--timeout", "30")
        self.assertEqual(result.returncode, 0, result.stderr)
        done = json.loads(result.stdout)
        self.assertEqual((done["state"], done["rc"]), ("ended", 0))
        self.assertTrue(done["session_id"].startswith("fake-"))
        got, = self.got()
        self.assertEqual((got["role"], got["job"], got["cwd"]), ("plan", "j1", str(self.folder)))
        self.assertEqual(got["args"][:2], ["--model", "m-plan"])
        message = got["args"][-1]
        for part in ("jflow plan session of job j1", "harness/agents/jflow-plan.md", "SPEC.md", str(self.ledger),
                     "say --by plan", "go"):
            self.assertIn(part, message)
        started, = self.lines("session.started")
        self.assertEqual((started["by"], started["name"], started["engine"], started["model"]),
                         ("chief", "plan-r1", "fake", "m-plan"))
        self.assertEqual(self.jflow("check", "--ledger", str(self.ledger)).returncode, 0)

    def test_an_empty_value_drops_its_group(self):
        self.engine({"roles": {}})
        self.start()
        self.session("wait", "--name", "plan-r1", "--timeout", "30")
        self.assertEqual(self.got()[0]["args"][0], "--")

    def test_one_session_per_name_and_the_slot_limit(self):
        self.engine({"max_live": 1})
        self.assertEqual(self.start(message="SLEEP=20").returncode, 0)
        result = self.start()
        self.assertEqual(result.returncode, 3)
        self.assertIn("plan-r1 is running", result.stderr)
        result = self.start(role="work", step="work")
        self.assertEqual(result.returncode, 5)
        self.assertIn("no free slot", result.stderr)
        self.assertEqual(self.session("stop", "--name", "plan-r1").returncode, 0)
        self.assertEqual(self.start(role="work", step="work").returncode, 0)

    def test_wake_resumes_the_conversation(self):
        self.start()
        first = json.loads(self.session("wait", "--name", "plan-r1", "--timeout", "30").stdout)["session_id"]
        result = self.session("wake", "--name", "plan-r1", "--message", "fix it", "--reason", "review")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.session("wait", "--name", "plan-r1", "--timeout", "30")
        got = self.got()[-1]["args"]
        self.assertEqual(got[:2], ["--resume", first])
        self.assertEqual(got[-1], "fix it")
        woken, = self.lines("session.woken")
        self.assertEqual((woken["name"], woken["reason"], woken["resumed"]), ("plan-r1", "review", True))

    def test_wake_without_resume_starts_afresh(self):
        self.engine({"resume": None})
        self.start()
        self.session("wait", "--name", "plan-r1", "--timeout", "30")
        self.session("wake", "--name", "plan-r1", "--message", "fix it", "--reason", "review")
        self.session("wait", "--name", "plan-r1", "--timeout", "30")
        message = self.got()[-1]["args"][-1]
        self.assertIn("A session before you", message)
        self.assertIn("harness/agents/jflow-plan.md", message)
        self.assertTrue(message.endswith("fix it"))
        self.assertIs(self.lines("session.woken")[0]["resumed"], False)

    def test_wake_refuses_a_running_session(self):
        self.start(message="SLEEP=20")
        result = self.session("wake", "--name", "plan-r1", "--message", "x", "--reason", "r")
        self.assertEqual(result.returncode, 3)
        self.session("stop", "--name", "plan-r1")

    def test_stop_and_wait_timeout(self):
        self.start(message="SLEEP=30")
        result = self.session("wait", "--name", "plan-r1", "--timeout", "1")
        self.assertEqual(result.returncode, 124)
        self.assertEqual(json.loads(result.stdout)["state"], "running")
        self.assertIn("idle_minutes", json.loads(result.stdout))
        pid = json.loads(self.session("list").stdout)[0]["pid"]
        self.assertEqual(self.session("stop", "--name", "plan-r1").returncode, 0)
        time.sleep(0.5)
        with self.assertRaises(OSError):
            os.kill(pid, 0)
        stopped, = self.lines("session.stopped")
        self.assertIs(stopped["was_running"], True)
        self.assertEqual(json.loads(self.session("list").stdout)[0]["state"], "ended")

    def test_a_read_only_review_is_written_from_its_answer(self):
        self.start(role="review", step="plan-review")
        result = self.session("wait", "--name", "plan-review-r1", "--timeout", "30")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["collected"], "out/review-plan-1.md")
        review = (self.folder / "out/review-plan-1.md").read_text()
        self.assertTrue(review.startswith("Verdict: approve"))
        self.assertNotIn("jflow-review:", review)
        done, = self.lines("review.done")
        self.assertEqual((done["by"], done["verdict"], done["high"], done["round"], done["via"]),
                         ("review", "approve", 0, 1, "jflow"))
        self.assertIn("read-only", self.got()[0]["args"][-1])

    def test_a_review_answer_without_its_last_line_is_not_recorded(self):
        self.start(role="review", step="plan-review", message="ANSWER=bad")
        result = self.session("wait", "--name", "plan-review-r1", "--timeout", "30")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("does not end with a jflow-review line", json.loads(result.stdout)["collected"])
        self.assertEqual(self.lines("review.done"), [])

    def test_stop_kills_a_tool_that_ignores_sigterm(self):
        self.start(message="TRAP SLEEP=60")
        for _ in range(50):
            if (self.folder / "out/got.jsonl").exists():
                break
            time.sleep(0.1)
        time.sleep(0.3)
        tool = self.got()[0]["pid"]
        self.assertEqual(self.session("stop", "--name", "plan-r1").returncode, 0)
        time.sleep(0.3)
        with self.assertRaises(OSError):
            os.kill(tool, 0)

    def test_waking_a_read_only_review_stays_read_only_and_is_collected_again(self):
        self.start(role="review", step="plan-review")
        self.session("wait", "--name", "plan-review-r1", "--timeout", "30")
        (self.folder / "out/review-plan-1.md").unlink()
        result = self.session("wake", "--name", "plan-review-r1", "--message", "again", "--reason", "r")
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.session("wait", "--name", "plan-review-r1", "--timeout", "30")
        self.assertEqual(json.loads(result.stdout)["collected"], "out/review-plan-1.md")
        args = self.got()[-1]["args"]
        self.assertEqual((args[0], args[2]), ("-o", "--resume"))
        self.assertEqual(len(self.lines("review.done")), 2)
        self.engine({"readonly_resume": None})
        self.session("wake", "--name", "plan-review-r1", "--message", "again", "--reason", "r")
        self.session("wait", "--name", "plan-review-r1", "--timeout", "30")
        args = self.got()[-1]["args"]
        self.assertEqual(args[0], "-o")
        self.assertNotIn("--resume", args)

    def test_wake_dry_run_starts_nothing(self):
        self.start()
        self.session("wait", "--name", "plan-r1", "--timeout", "30")
        result = self.session("wake", "--name", "plan-r1", "--message", "m", "--reason", "r", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["argv"][2], "--resume")
        time.sleep(1)
        self.assertEqual(len(self.got()), 1)
        self.assertEqual(self.lines("session.woken"), [])

    def test_two_starts_at_once_launch_one_session(self):
        command = [sys.executable, str(JFLOW), "session", "start", "--ledger", str(self.ledger), "--job", "j1",
                   "--role", "plan", "--step", "plan", "--round", "1", "--message", "SLEEP=20"]
        runs = [subprocess.Popen(command, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                for _ in range(4)]
        codes = sorted(run.wait() for run in runs)
        self.assertEqual(codes, [0, 3, 3, 3])
        self.assertEqual(len(self.lines("session.started")), 1)

    def test_the_real_engine_files_resume_and_review_read_only(self):
        for name in ("claude", "codex"):
            folder = self.work_root / name
            (folder / "out/sessions").mkdir(parents=True)
            self.add("job.added", job=name, flow="research", type="web", exit=["none"], spec="s",
                     folder=str(folder), engine=name)
            for step, role in (("plan", "plan"), ("plan-review", "review")):
                record = {"name": f"{step}-r1", "role": role, "step": step, "round": 1, "engine": name,
                          "readonly": name == "codex" and role == "review", "turn": 1, "pid": None,
                          "session_id": "0123abcd-0000-0000-0000-000000000000",
                          "log": str(folder / "x.log"), "rc": str(folder / "x.rc")}
                (folder / f"out/sessions/{step}-r1.json").write_text(json.dumps(record))
                result = self.session("wake", "--name", f"{step}-r1", "--message", "next", "--reason", "r",
                                      "--dry-run", job=name)
                self.assertEqual(result.returncode, 0, result.stderr)
                argv = json.loads(result.stdout)["argv"]
                self.assertEqual(argv[0], name)
                self.assertTrue(argv[-1].endswith("next"))
                if record["readonly"]:  # codex resume takes no sandbox or -o: a fresh read-only turn
                    self.assertNotIn(record["session_id"], argv)
                    self.assertEqual(argv[argv.index("-s") + 1], "read-only")
                    self.assertIn("-o", argv)
                else:
                    self.assertIn(record["session_id"], argv)
                    self.assertEqual(argv[-1], "next")

    def test_a_round_counted_again_starts_clean_and_keeps_the_earlier_review(self):
        self.start(role="review", step="plan-review")
        self.session("wait", "--name", "plan-review-r1", "--timeout", "30")
        first = (self.folder / "out/review-plan-1.md").read_text()
        self.start(role="review", step="plan-review")  # rounds count from 1 again after a return
        result = self.session("wait", "--name", "plan-review-r1", "--timeout", "30")
        collected = json.loads(result.stdout)["collected"]
        self.assertEqual(collected, "out/review-plan-1-plan-review-r1-2.md")
        self.assertEqual((self.folder / "out/review-plan-1.md").read_text(), first)
        self.assertEqual([x["file"] for x in self.lines("review.done")], ["out/review-plan-1.md", collected])
        self.assertNotIn("A session before you", self.got()[-1]["args"][-1])
        self.session("start", "--role", "plan", "--step", "plan", "--round", "1", "--message", "m", "--restart")
        self.session("wait", "--name", "plan-r1", "--timeout", "30")
        self.assertIn("A session before you", self.got()[-1]["args"][-1])

    def test_last_shows_the_end_of_the_log(self):
        self.start(message="EXIT3")
        self.assertEqual(json.loads(self.session("wait", "--name", "plan-r1", "--timeout", "30").stdout)["rc"], 3)
        result = self.session("last", "--name", "plan-r1")
        self.assertIn("session_id", result.stdout)
        self.assertIn("exit 3", result.stdout)

    def test_the_engine_file_beside_the_script(self):
        (self.home / "engines/fake.json").unlink()
        result = self.start()
        self.assertEqual(result.returncode, 2)
        self.assertIn("no engine file for fake", result.stderr)
        for name in ("claude", "codex"):
            self.add("job.added", job=name, flow="research", type="web", exit=["none"], spec="s",
                     folder=str(self.work_root / name), engine=name)
            result = self.session("start", "--role", "plan", "--step", "plan", "--round", "1", "--message", "m",
                                  "--dry-run", job=name)
            self.assertEqual(result.returncode, 0, result.stderr)
            argv = json.loads(result.stdout)["argv"]
            self.assertEqual(argv[0], name)
            self.assertTrue(argv[-1].startswith("You are the jflow plan session"))


if __name__ == "__main__":
    unittest.main()
