"""jflow session: start, wait for, wake and stop role sessions of any agent tool.

Chief calls these and never a tool's own command, so a new tool needs one engine file and no
change here or in the cards. Every tool runs one process per turn: a start runs the first turn,
a wake runs the next turn of the same conversation (the tool's resume) or, when the tool cannot
resume, a new session that reads the state of out/ and repo/.

  jflow session start --ledger FILE --job JOB --role ROLE --step STEP --round N --message TEXT [--dry-run]
      Start the session <STEP>-r<N> in the job folder, in the background. Exit 3 when one of that
      name runs, 5 when the engine has no free slot (max_live). --dry-run prints the command only.
  jflow session wait  ... --name NAME [--timeout SECONDS]
      Wait until it ends; print its exit status and session id. A read-only review's answer is
      written to its review file and review.done here. Exit 124 at the timeout, with idle_minutes:
      the minutes since anything in the job folder or its ledger lines changed.
  jflow session wake  ... --name NAME --message TEXT --reason TEXT
      The next turn. Exit 3 while it runs.
  jflow session stop  ... --name NAME
      Stop it (its process group, after checking the process is this session's).
  jflow session list  --ledger FILE [--job JOB]
      Every session of the ledger's jobs as JSON: name, job, role, engine, model, state, pid.
  jflow session last  ... --name NAME [--lines N]
      The end of its last log and its exit status.

The engine is `engine` of the job's job.added line, else `engine` of the policy, else claude. Its
file is <ledger folder>/engines/<engine>.json, else engines/<engine>.json beside this file. The
session gets JFLOW_ROLE, JFLOW_JOB, JFLOW_LEDGER and JFLOW (this jflow.py) in its environment.
Its files are in <job folder>/out/sessions/: <name>.json, and per turn <name>-<turn>.log, .rc and
(read-only review) .answer.md.

Called by jflow.py, which hands over itself as `j`.
"""
import calendar
import contextlib
import fcntl
import glob
import json
import os
import re
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.realpath(__file__))
HEADER = re.compile(r"^[\s`>]*jflow-review:\s*(\{.*\})[\s`]*$")


@contextlib.contextmanager
def locked(home):
    """One start, wake or collect at a time per chief home, so the check that no session of a
    name runs, the slot count and the launch happen together."""
    with open(os.path.join(home, ".jflow-session.lock"), "a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def load_engine(home, name):
    for folder in (os.path.join(home, "engines"), os.path.join(HERE, "engines")):
        path = os.path.join(folder, f"{name}.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as handle:
                return json.load(handle)
    return None


def fill(template, values):
    """The argv of a template: {key} is replaced; a list in it is a group that is left out when
    one of its keys has no value."""
    argv = []
    for item in template:
        group = item if isinstance(item, list) else [item]
        keys = [k for part in group for k in re.findall(r"\{(\w+)\}", part)]
        empty = [k for k in keys if values.get(k) in (None, "")]
        if empty and isinstance(item, list):
            continue
        if empty:
            raise ValueError(f"the engine command needs {', '.join(empty)}")
        argv += [re.sub(r"\{(\w+)\}", lambda m: str(values[m.group(1)]), part) for part in group]
    return argv


def group_alive(pgid):
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def alive(record):
    """Is the session's process still running? Checks the command line, so a reused pid is not it."""
    pid = record.get("pid")
    if not pid:
        return False
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    command = subprocess.run(["ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True).stdout
    return record["rc"] in command


class Job:
    def __init__(self, args, j):
        self.j, self.ledger = j, os.path.abspath(os.path.expanduser(args.ledger))
        self.home, self.name = os.path.dirname(self.ledger), args.job
        lines = [x for x in j.read_ledger(self.ledger)[0] if x["job"] == args.job]
        added = j.last(lines, "job.added")
        if not added:
            j.die(f"no job {args.job} in {self.ledger}")
        self.folder = added["folder"]
        self.engine_name = added.get("engine") or j.policy(self.ledger).get("engine") or "claude"
        self.engine = load_engine(self.home, self.engine_name)
        if self.engine is None:
            j.die(f"no engine file for {self.engine_name} ({self.home}/engines/ or {HERE}/engines/)")
        self.sessions = os.path.join(self.folder, "out", "sessions")

    def use_engine(self, record):
        """The engine the session was started with, even when the job's or the policy's changed."""
        if record.get("engine") and record["engine"] != self.engine_name:
            self.engine_name, self.engine = record["engine"], load_engine(self.home, record["engine"])
            if self.engine is None:
                self.j.die(f"no engine file for {record['engine']}, the engine of this session")

    def record(self, name):
        try:
            with open(os.path.join(self.sessions, f"{name}.json"), encoding="utf-8") as handle:
                return json.load(handle)
        except (OSError, ValueError):
            return None

    def save(self, record):
        os.makedirs(self.sessions, exist_ok=True)
        with open(os.path.join(self.sessions, f"{record['name']}.json"), "w", encoding="utf-8") as handle:
            json.dump(record, handle, indent=1)

    def message(self, role, text, readonly, again=False):
        jflow = os.path.join(HERE, "jflow.py")
        parts = [f"You are the jflow {role} session of job {self.name}. Your card is "
                 f"{os.path.join(os.path.dirname(HERE), 'agents', f'jflow-{role}.md')}: read it first and follow it. "
                 f"The contract every session shares is {os.path.join(HERE, 'SPEC.md')}. "
                 f"Your current folder is the job folder {self.folder}; the ledger is {self.ledger}. "
                 f"The jflow command is `python3 {jflow}`; write every ledger line with "
                 f"`python3 {jflow} say --by {role} <kind> key=value ...`, never by hand."]
        if readonly:
            parts.append("You run read-only: you can write no file and no ledger line. Give your review "
                         "file, whole, as your final answer, ending with the jflow-review line your card shows.")
        if again:
            parts.append("A session before you worked on this step and stopped; its state is in the ledger, "
                         "out/ and repo/. Read them and go on from there.")
        return "\n\n".join(parts + [text])

    def launch(self, record, template, message, dry=False):
        record["turn"] = record.get("turn", 0) + 1
        base = os.path.join(self.sessions, f"{record['name']}-{record['turn']}")
        record.update(log=base + ".log", rc=base + ".rc", answer=base + ".answer.md" if record["readonly"] else None)
        record.pop("collected", None)
        values = {"message": message, "model": record.get("model"), "effort": record.get("effort"),
                  "job_folder": self.folder, "home": self.home, "answer_file": record["answer"],
                  "session_id": record.get("session_id")}
        try:
            argv = fill(template, values)
        except ValueError as e:
            self.j.die(str(e))
        if dry:
            print(json.dumps({"argv": argv}))
            return None
        drop = set(self.engine.get("env_drop", []))
        for path in glob.glob(os.path.join(HERE, "engines", "*.json")) + glob.glob(os.path.join(self.home, "engines", "*.json")):
            try:  # the markers of every tool: the chief's own tool may be another than the session's
                with open(path, encoding="utf-8") as handle:
                    drop.update(json.load(handle).get("env_drop", []))
            except (OSError, ValueError):
                pass
        env = {k: v for k, v in os.environ.items() if k not in drop}
        env.update(JFLOW_ROLE=record["role"], JFLOW_JOB=self.name, JFLOW_LEDGER=self.ledger,
                   JFLOW=os.path.join(HERE, "jflow.py"))
        os.makedirs(self.sessions, exist_ok=True)
        with open(record["log"], "ab") as log:
            process = subprocess.Popen([sys.executable, os.path.realpath(__file__), "_child", record["rc"], "--", *argv],
                                       cwd=self.folder, env=env, stdin=subprocess.DEVNULL, stdout=log,
                                       stderr=subprocess.STDOUT, start_new_session=True)
        record["pid"] = process.pid
        self.save(record)
        return process.pid

    def all_records(self):
        """Every session record of every job in the ledger."""
        found = []
        for line in self.j.read_ledger(self.ledger)[0]:
            if line["kind"] == "job.added" and line.get("folder"):
                for path in glob.glob(os.path.join(line["folder"], "out", "sessions", "*.json")):
                    try:
                        with open(path, encoding="utf-8") as handle:
                            found.append(dict(json.load(handle), job=line["job"]))
                    except (OSError, ValueError):
                        pass
        return {(r["job"], r["name"]): r for r in found}.values()


def under_lock(action):
    def run(args, job):
        if args.dry_run:
            return action(args, job)
        with locked(job.home):
            return action(args, job)
    return run


@under_lock
def start(args, job):
    name =args.name or f"{args.step}-r{args.round}"
    old = job.record(name) or {}
    if alive(old) and not args.dry_run:
        job.j.die(f"{name} is running (pid {old['pid']}): wait for it or stop it", 3)
    live = [r for r in job.all_records() if r.get("engine") == job.engine_name and alive(r)]
    if len(live) >= job.engine.get("max_live", 3) and not args.dry_run:
        job.j.die(f"no free slot: {len(live)} {job.engine_name} sessions run (max_live)", 5)
    card = os.path.join(os.path.dirname(HERE), "agents", f"jflow-{args.role}.md")
    if not os.path.exists(card):
        job.j.die(f"no card {card}: jflow.py must stay beside harness/agents")
    readonly = args.role == "review" and "readonly_start" in job.engine
    role = job.engine.get("roles", {}).get(args.role, {})
    record = {"name": name, "role": args.role, "step": args.step, "round": args.round, "engine": job.engine_name,
              "model": role.get("model"), "effort": role.get("effort"), "readonly": readonly,
              "turn": old.get("turn", 0)}
    template = job.engine["readonly_start" if readonly else "start"]
    pid = job.launch(record, template, job.message(args.role, args.message, readonly, again=args.restart),
                     dry=args.dry_run)
    if pid is None:
        return 0
    job.j.append(job.ledger, "chief", job.name, "session.started", name=name, step=args.step, role=args.role,
                 round=args.round, engine=job.engine_name, model=record["model"], effort=record["effort"],
                 pid=pid, log=os.path.relpath(record["log"], job.folder), readonly=readonly)
    print(json.dumps({"name": name, "pid": pid, "log": record["log"]}))
    return 0


def session_id(job, record):
    if record.get("session_id") or not job.engine.get("session_id"):
        return record.get("session_id")
    try:
        with open(record["log"], encoding="utf-8", errors="replace") as handle:
            found = re.search(job.engine["session_id"], handle.read())
    except OSError:
        return None
    if found:
        record["session_id"] = found.group(1)
        job.save(record)
    return record.get("session_id")


def collect(job, record):
    """Write a read-only review's answer as its review file and review.done. Return what happened."""
    try:
        with open(record["answer"], encoding="utf-8") as handle:
            text = handle.read()
    except OSError:
        return "not recorded: no answer file"
    lines = text.rstrip().splitlines()
    while lines and lines[-1].strip() in ("", "```"):
        lines.pop()
    found = HEADER.match(lines[-1]) if lines else None
    try:
        result = json.loads(found.group(1)) if found else None
    except ValueError:
        result = None
    if not isinstance(result, dict):
        return "not recorded: the answer does not end with a jflow-review line holding a JSON object"
    name = f"out/review-{record['step'].split('-')[0]}-{record['round']}.md"
    if os.path.exists(os.path.join(job.folder, name)):  # a round counted again: keep the earlier file
        name = name[:-3] + f"-{record['name']}-{record['turn']}.md"
    fields = {k: v for k, v in result.items() if k in ("verdict", "high", "commit", "targets")}
    fields.update(step=record["step"], round=record["round"], file=name, via="jflow")
    path = os.path.join(job.folder, name)
    body = "\n".join(lines[:-1]).rstrip()
    while body.endswith("```"):
        body = body[:-3].rstrip()
    with open(path, "w", encoding="utf-8") as handle:  # the file first: a line never names a missing file
        handle.write(body + "\n")
    import jflow_ledger  # beside this file
    problems = jflow_ledger.write(job.j, job.ledger, job.name, "review", "review.done", fields,
                                  os.path.join(job.folder, "repo"))
    if problems:
        os.unlink(path)
        return "not recorded: " + "; ".join(problems)
    return name


def idle_minutes(job):
    newest = 0.0
    for top in (os.path.join(job.folder, "out"), os.path.join(job.folder, "repo")):
        for root, dirs, files in os.walk(top):
            dirs[:] = [d for d in dirs if d != ".git"]
            for name in files:
                try:
                    newest = max(newest, os.path.getmtime(os.path.join(root, name)))
                except OSError:
                    pass
    for line in job.j.read_ledger(job.ledger)[0]:
        if line["job"] == job.name and line.get("by") != "chief":
            try:
                newest = max(newest, calendar.timegm(time.strptime(line["t"], "%Y-%m-%dT%H:%M:%SZ")))
            except (KeyError, ValueError):
                pass
    return round((time.time() - newest) / 60, 1) if newest else None


def wait(args, job):
    record = job.record(args.name) or job.j.die(f"no session {args.name} in job {job.name}")
    job.use_engine(record)
    end = time.time() + args.timeout if args.timeout else None
    while alive(record):
        if end and time.time() >= end:
            print(json.dumps({"name": args.name, "state": "running", "idle_minutes": idle_minutes(job)}))
            return 124
        time.sleep(2)
    try:
        with open(record["rc"], encoding="utf-8") as handle:
            rc = int(handle.read().strip())
    except (OSError, ValueError):
        rc = None  # stopped, or killed before it could write its status
    done = {"name": args.name, "state": "ended", "rc": rc, "session_id": session_id(job, record)}
    if record.get("readonly"):
        turn = record.get("turn")
        with locked(job.home):
            record = job.record(args.name)  # another wait may have collected it, or a wake begun a turn
            if record.get("turn") == turn and not record.get("collected"):
                record["collected"] = collect(job, record)
                job.save(record)
        done["collected"] = record.get("collected") or "a newer turn runs: wait for it"
    print(json.dumps(done))
    return 0


@under_lock
def wake(args, job):
    record = job.record(args.name) or job.j.die(f"no session {args.name} in job {job.name}")
    job.use_engine(record)
    if alive(record) and not args.dry_run:
        job.j.die(f"{args.name} is running (pid {record['pid']}): wait for it or stop it first", 3)
    readonly = record.get("readonly")
    template = job.engine.get("readonly_resume" if readonly else "resume")
    resumed = bool(template and session_id(job, record))
    if resumed:
        pid = job.launch(record, template, args.message, dry=args.dry_run)
    else:
        record.pop("session_id", None)
        pid = job.launch(record, job.engine["readonly_start" if readonly else "start"],
                         job.message(record["role"], args.message, readonly, again=True), dry=args.dry_run)
    if pid is None:
        return 0
    job.j.append(job.ledger, "chief", job.name, "session.woken", name=args.name, reason=args.reason, pid=pid,
                 resumed=resumed)
    print(json.dumps({"name": args.name, "pid": pid, "resumed": resumed}))
    return 0


def stop(args, job):
    record = job.record(args.name) or job.j.die(f"no session {args.name} in job {job.name}")
    running = alive(record)  # checked by its command line once; then its whole group is the session
    if running:
        for sig, wait_s in ((signal.SIGTERM, 15), (signal.SIGKILL, 5)):
            try:
                os.killpg(record["pid"], sig)
            except OSError:
                break
            end = time.time() + wait_s
            while group_alive(record["pid"]) and time.time() < end:
                time.sleep(0.2)
            if not group_alive(record["pid"]):
                break
    job.j.append(job.ledger, "chief", job.name, "session.stopped", name=args.name, was_running=running)
    return 0


def last(args, job):
    record = job.record(args.name) or job.j.die(f"no session {args.name} in job {job.name}")
    try:
        with open(record["log"], encoding="utf-8", errors="replace") as handle:
            print("".join(handle.readlines()[-args.lines:]), end="")
    except OSError:
        print("(no log)")
    try:
        with open(record["rc"], encoding="utf-8") as handle:
            print(f"\n[exit {handle.read().strip()}]")
    except OSError:
        print("\n[running]" if alive(record) else "\n[no exit status]")
    return 0


def session(args, j):
    if args.action == "list":
        class Lister(Job):
            def __init__(self):  # every job of the ledger; no engine needed
                self.j, self.ledger = j, os.path.abspath(os.path.expanduser(args.ledger))
        rows = [{"job": r["job"], "name": r["name"], "role": r.get("role"), "engine": r.get("engine"),
                 "model": r.get("model"), "state": "running" if alive(r) else "ended", "pid": r.get("pid"),
                 "session_id": r.get("session_id")}
                for r in Lister().all_records() if not args.job or r["job"] == args.job]
        print(json.dumps(rows, indent=1))
        return 0
    if not args.job:
        j.die(f"session {args.action} needs --job")
    job = Job(args, j)
    if args.action != "start" and not args.name:
        j.die(f"session {args.action} needs --name")
    if args.action == "start" and not (args.role and args.step and args.round):
        j.die("session start needs --role, --step and --round")
    return {"start": start, "wait": wait, "wake": wake, "stop": stop, "last": last}[args.action](args, job)


def register(commands, run):
    p = commands.add_parser("session", help="start, wait for, wake and stop role sessions")
    p.add_argument("action", choices=("start", "wait", "wake", "stop", "list", "last"))
    p.add_argument("--ledger", required=True)
    p.add_argument("--job")
    p.add_argument("--name")
    p.add_argument("--role", choices=("plan", "test", "work", "review"))
    p.add_argument("--step")
    p.add_argument("--round", type=int)
    p.add_argument("--message", default="")
    p.add_argument("--reason", default="")
    p.add_argument("--timeout", type=int)
    p.add_argument("--lines", type=int, default=40)
    p.add_argument("--restart", action="store_true", help="start: tell it a session before it stopped here")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(run=run)


def child(rc_path, argv):
    """Run the tool and write its exit status (the session's process; its group is the session)."""
    try:
        code = subprocess.call(argv)
    except OSError as e:
        print(f"jflow session: cannot run {argv[0]}: {e}", flush=True)
        code = 127
    with open(rc_path, "w", encoding="utf-8") as handle:
        handle.write(f"{code}\n")
    return code


if __name__ == "__main__":
    if sys.argv[1:2] == ["_child"] and sys.argv[3:4] == ["--"]:
        sys.exit(child(sys.argv[2], sys.argv[4:]))
    sys.exit("run it through jflow.py")
