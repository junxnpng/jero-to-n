#!/usr/bin/env python3
"""jflow delivery script (plan 4): one tick launches, wakes and routes reviews from the ledger.

Usage: deliver.py tick

Run from cron every minute. Standard library only. Off (exit 0, nothing written) when the
config is missing or `enabled` is not JSON true; a bad config value ends in one line before
anything is created. One tick at a time (run/deliver.lock, never waited for);
the whole tick is cut at `timeouts.tick` seconds (55), killing the process group of the
command in flight, and every command has its own timeout.

Order of a tick:
  1. fold the ledger; a broken line -> one escalate, nothing else.
  2. read the session list; it is not trusted when the command fails, the output is not JSON,
     or the full session id of the last attempt of any open task is missing. Then the tick
     launches, wakes, stops and relaunches nothing; after three such ticks it escalates once.
  3. ledger-only work of jflowledger.tick_ledger (answers -> wake messages, moved heads).
  4. launch reservations without an ack (180 s): relaunch only when the name was never seen
     and no attempt attached (three tries), escalate when the session sits for 10 min.
  5. flow table: review requests -> review tasks, results -> pass check, events, answers,
     stops, idle sessions, limit resets.
  6. GPT reviews, one detached `codex exec` per review under bin/gpt_run.py (docs/gpt-review.md):
     right after the fold, pass A finds the runs by their marker in /proc, writes `ended` for
     the ones that are over and kills the ones past `timeouts.gpt_review` or cancelled; here,
     pass B starts waiting reviews within `slots.gpt` (the `gpt-run` line first, then the
     process) and records the outcome of the runs that ended (result file and exit status,
     or `gpt_failed`).
  7. wakes: one per recipient per tick, only for a session idle two trusted ticks in a row
     whose own last line is wait/request/close/msg-ack. Just before `claude stop` the list is
     read again: the row must still be idle and its short id must name it alone. Resume only
     after a re-read list shows it done/stopped with no live pid; anything else escalates and
     resumes nothing. Possible copies are escalated, never stopped.
  8. new launches within the slots (counted once per full session id, this tick's included),
     the usage-limit gate, and task folders whose real path is below the role's root.
  9. Claude review sessions are stopped once their result line is in the ledger.
 10. run/deliver.heartbeat.

Every ledger line goes through jflowledger.commit with a fixed key, so a tick that died anywhere
can be run again and only fills in what is missing. A command whose outcome is unknown
(timeout) is not repeated; the next tick reconciles first.
"""
import fcntl
import hashlib
import json
import os
import re
import signal
import stat
import subprocess
import sys
import time
from collections import namedtuple
from contextlib import contextmanager

sys.dont_write_bytecode = True  # never leave __pycache__ in the installed (dist) tree
HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import jflowledger as L  # noqa: E402

TIMEOUTS = {"agents": 15, "bg": 30, "stop": 30, "resume": 30, "tick": 55,
            "stop_confirm": 10, "gpt_review": 3600}
ACK_WAIT = 180          # launch reservation without an ack
STUCK = 600             # a reserved or blocked session sits this long -> escalate
WAKE_ACK = 300          # wake reservation without wake-ack
MSG_ACK = 300           # delivered message without msg-ack
IDLE = 600              # active task, session done, no progress
LIMIT_FRESH = 1800      # limits.json older than this is "unknown"
LIMIT_RESET = 1800      # reset time when unknown
SUSPECT_TICKS = 3
TRIES = 3
LIVE = ("working", "busy", "blocked")
# `claude agents` rows (seen in the sandbox, C-3): a session at work is `status: busy`; one that
# ended its turn is `status: idle` with state done, blocked or working. Rows without a status
# (older lists, test fakes) fall back to the state alone.
STOPPED = ("done", "stopped")  # after `claude stop` the row reads state stopped, no pid (C-3)
SELF_STOP_EVS = ("wait", "request", "close", "msg-ack")  # the session's last line: it stopped


def ended(d):
    """The session's turn is over (wakeable once the other conditions hold)."""
    if d.get("status") is not None:
        return d.get("status") == "idle"
    return d.get("state") in STOPPED


def holds_slot(d):
    """A session that takes a Claude slot: not idle and not done."""
    if d.get("status") is not None:
        return d.get("status") != "idle" and d.get("state") not in STOPPED
    return d.get("state") in LIVE
# The verdict rule, said to every reviewer in what it is handed (docs/review-rules.md).
SEVERITY_LINE = ("verdict: fix only for a High finding (breaks the goal or done-when given in this "
                 "request, loses data, or opens a security hole) or a Medium that breaks a named "
                 "done-when item (write it as `Medium blocking`, with the item's number). Judge "
                 "blocking only against that goal and done-when, not against what the reviewed "
                 "text adds; only actual data loss or a security hole is High wherever it sits. "
                 "Low never blocks.")
ROUNDS_RULES = ("Check that each `fixed` row is fixed. Do not block again on a `deferred` row unless "
                "it breaks the goal or done-when. Review everything else independently, as a "
                "first review. The result files are named for the record; do not open them.")
NO_ROUNDS = ("This is not the first review request of the task, and the author gave no "
             "previous-round table (no `ROUNDS.md`). Review independently, as a first review.")


def goal_lines(st, author):
    """The author task's registered goal and done-when (the plan line), for every review
    request: the done-when as a numbered list, one registered item per line."""
    p = st.plan_of(author) if author is not None else {}
    items = [str(x) for x in p.get("done_when") or []]
    done = "".join(f"\n  {i}. {x}" for i, x in enumerate(items, 1)) or " (none registered)"
    return f"- Goal: {p.get('goal') or '(none registered)'}\n- Done when:{done}\n"


def rounds_section(author, req_id):
    """The previous-round table of the request (the table rows of the author's ROUNDS.md,
    stored on the request line; never checked) with what a reviewer does with it. A later request
    without one says so; a first request without one gets no section."""
    req = L.request_by_id(author, req_id) if author is not None else None
    if req is None:
        return ""
    rounds = (req.get("rounds") or "").strip()
    if rounds:
        return f"\n## Previous rounds\n\n{rounds}\n\n{ROUNDS_RULES}\n"
    if L.review_requests(author)[0].get("id") == req_id:
        return ""
    return f"\n## Previous rounds\n\n{NO_ROUNDS}\n"


OPEN_PLAN_STATES = ("reserved", "active", "waiting", "review-requested", "in-review", "fix",
                    "passed", "go-asked", "go-given", "pr-open", "blocked", "stopped-limit")
NO_PROGRESS_EVS = ("msg-ack", "msg-done", "wake-ack", "ack", "gpt-running", "deliver", "msg", "msg-drop",
                   "reserve", "launch", "reserve-expire", "escalate")


class TickTimeout(Exception):
    pass


class Res:
    def __init__(self, rc, out="", err=""):
        self.rc, self.out, self.err = rc, out, err

    @property
    def ok(self):
        return self.rc == 0


CURRENT = []  # the command run() is waiting for: [(Popen, argv)]; the tick timeout kills it


def kill_group(p):
    """Kill a child's process group and reap the child."""
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except OSError:
        pass
    for s in (p.stdout, p.stderr):
        try:
            if s:
                s.close()
        except OSError:
            pass
    try:
        p.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass


def _child_sigmask():
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGALRM})


# Popen runs this in the GPT wrapper's child before the exec. Keep it a function, never None:
# with a preexec_fn CPython forks instead of using vfork, so the launch deadline's SIGALRM can
# interrupt the tick's wait for the exec (with vfork the tick is held in the kernel until the
# child execs, and a child stopped before its exec would hold the tick and its lock).
GPT_PREEXEC = _child_sigmask


def run(args, timeout, cwd=None, env=None):
    """Run a command in its own process group; on timeout kill the group. rc is the exit code,
    -1 when it could not start, "timeout" when it was cut."""
    # the tick alarm is held from fork until the child is in CURRENT, so a cut never misses
    # it; the child gets the alarm unblocked again
    old = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM})
    try:
        p = subprocess.Popen(args, cwd=cwd, env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, text=True,
                             start_new_session=True, preexec_fn=_child_sigmask)
        CURRENT.append((p, args))
    except OSError as e:
        return Res(-1, "", str(e))
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, old)
    try:
        out, err = p.communicate(timeout=timeout)
        return Res(p.returncode, out, err)
    except subprocess.TimeoutExpired:
        kill_group(p)
        return Res("timeout", "", "")
    except TickTimeout:
        kill_group(p)  # the whole tick was cut while this command ran
        CUT.append(" ".join(os.path.basename(str(a)) for a in args[:3]))
        raise
    finally:
        if CURRENT and CURRENT[-1][0] is p:
            CURRENT.pop()


CUT = []  # commands killed by the tick timeout


def cut_current():
    """The whole tick was cut: kill the group of any command still in flight. The outcome
    stays unknown; the next tick reconciles from the ledger and the list before redoing it."""
    while CURRENT:
        p, args = CURRENT.pop()
        kill_group(p)
        CUT.append(" ".join(os.path.basename(str(a)) for a in args[:3]))
    return CUT


def crash_point(name):
    """Tests: JFLOW_TEST_DELIVER_CRASH=<name> kills the tick at that point."""
    if os.environ.get("JFLOW_TEST_DELIVER_CRASH") == name:
        raise RuntimeError(f"test crash at {name}")


def ts(line):
    return L.parse_t((line or {}).get("t")) or 0.0


def when(v):
    """epoch seconds from an ISO string or a number (seconds or milliseconds); None if neither."""
    if isinstance(v, (int, float)):
        return v / 1000.0 if v > 1e11 else float(v)
    if isinstance(v, str):
        try:
            return when(float(v))
        except ValueError:
            return L.parse_t(v)
    return None


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)


def proc_alive(pid):
    try:
        return os.path.exists(f"/proc/{int(pid)}")
    except (TypeError, ValueError):
        return False


def inside(path, root, strict=False):
    """The real path of `path` is `root` or below it (strict: below it only)."""
    p, r = os.path.realpath(path), os.path.realpath(root)
    return p.startswith(r + os.sep) or (p == r and not strict)


def write_new(path, text):
    """Write a file without following a symlink at its name (a planted link is refused)."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o644)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)


def dotless(s):
    return re.sub(r"[^A-Za-z0-9-]", "-", s)


def parse_header(text):
    """The first three lines of a review result -> (verdict, open_high, target) or None."""
    head = [ln.strip() for ln in text.splitlines()[:3]]
    d = {}
    for ln in head:
        k, sep, v = ln.partition(":")
        if sep:
            d[k.strip()] = v.strip()
    if set(d) != {"verdict", "open_high", "target"} or d["verdict"] not in ("pass", "fix"):
        return None
    try:
        oh = int(d["open_high"])
    except ValueError:
        return None
    if oh < 0:
        return None
    return d["verdict"], oh, d["target"]


class PathError(L.JflowError):
    """A folder or file would land outside the root it belongs to."""


# ============================================================ GPT runs (docs/gpt-review.md)
# A run is the processes whose environment holds JFLOW_GPT_RUN=<queue id> (marked) and every
# descendant of a marked one by the parent chain. The wrapper (bin/gpt_run.py) is the marked
# process that also holds JFLOW_GPT_WRAPPER=<queue id> and whose parent is not in the run; it
# is a subreaper, so orphans of the run stay in its chain. Nothing is ever found or signalled
# by a stored pid, process group or session.
RUN_ENV, WRAP_ENV = "JFLOW_GPT_RUN", "JFLOW_GPT_WRAPPER"
GPT_RUN = os.path.join(HERE, "gpt_run.py")
LAUNCH = 5            # seconds the tick waits for the wrapper's exec and the grant (D3d)
REVIEW_STOP = 8       # limit of each list read and `claude stop` of step_review_stops (D11)
RESULT_MAX = 1 << 20  # bytes of a GPT result file
OUT_TAIL = 4096       # bytes of a run's out file read for the failure reason
GPT_PROMPT = "Read the file {body} and do exactly what it says; it is the whole request."


class LaunchTimeout(Exception):
    pass


class FolderUsed(Exception):
    """A run or control folder that is not empty: something ran there; never reused."""


Proc = namedtuple("Proc", "pid ppid start live run wrap")


def proc_stat(pid):
    """(state, parent pid, start time) from /proc/<pid>/stat, or None when it is gone."""
    try:
        with open(f"/proc/{pid}/stat", "rb") as f:
            raw = f.read().decode("ascii", "replace")
    except OSError:
        return None
    rest = raw[raw.rfind(")") + 2:].split()
    try:
        return rest[0], int(rest[1]), int(rest[19])
    except (IndexError, ValueError):
        return None


def threads_live(pid):
    """A thread-group leader that reads `Z` while another thread still runs is a live process
    (its main thread called pthread_exit): look at its tasks."""
    try:
        tids = os.listdir(f"/proc/{pid}/task")
    except OSError:
        return False
    for tid in tids:
        try:
            with open(f"/proc/{pid}/task/{tid}/stat", "rb") as f:
                raw = f.read().decode("ascii", "replace")
        except OSError:
            continue
        rest = raw[raw.rfind(")") + 2:].split()
        if rest and rest[0] not in ("Z", "X"):
            return True
    return False


def _environ(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return b""


def proc_marks(pid, leader_gone=False):
    """(JFLOW_GPT_RUN, JFLOW_GPT_WRAPPER) values of a process; whole NUL-separated entries
    only. An environment that cannot be read counts as unmarked. A leader whose main thread
    exited has no readable environ of its own: a live thread's is read instead."""
    raw = _environ(f"/proc/{pid}/environ")
    if not raw and leader_gone:
        try:
            tids = os.listdir(f"/proc/{pid}/task")
        except OSError:
            tids = []
        for tid in tids:
            raw = _environ(f"/proc/{pid}/task/{tid}/environ")
            if raw:
                break
    run = wrap = None
    for e in raw.split(b"\0"):
        if e.startswith(b"JFLOW_GPT_RUN="):
            run = e.split(b"=", 1)[1].decode("utf-8", "replace")
        elif e.startswith(b"JFLOW_GPT_WRAPPER="):
            wrap = e.split(b"=", 1)[1].decode("utf-8", "replace")
    return run, wrap


def proc_table():
    """pid -> Proc for every process in /proc. A zombie with no live thread is kept as a link of
    the parent chains but is not live (never counted, never signalled)."""
    out = {}
    for name in os.listdir("/proc"):
        if not name.isdigit():
            continue
        pid = int(name)
        s = proc_stat(pid)
        if s is None:
            continue
        state, ppid, start = s
        zombie = state in ("Z", "X")
        live = not zombie or threads_live(pid)
        run, wrap = proc_marks(pid, leader_gone=zombie and live)
        out[pid] = Proc(pid, ppid, start, live, run, wrap)
    return out


def run_procs(table, qids=None):
    """queue id -> [Proc] of the run: its marked processes and all their descendants (a child
    counts only when it did not start before its parent), zombies included."""
    kids = {}
    for p in table.values():
        kids.setdefault(p.ppid, []).append(p)
    out = {}
    for p in table.values():
        if p.run and (qids is None or p.run in qids):
            out.setdefault(p.run, {})[p.pid] = p
    for procs in out.values():
        todo = list(procs.values())
        while todo:
            par = todo.pop()
            for c in kids.get(par.pid, []):
                if c.pid not in procs and c.start >= par.start:
                    procs[c.pid] = c
                    todo.append(c)
    return {q: sorted(v.values()) for q, v in out.items()}


def runs_alive(qids=None, table=None):
    """queue id -> live processes, for every run (of `qids`, when given) that has one."""
    res = {}
    for q, procs in run_procs(proc_table() if table is None else table, qids).items():
        live = [p for p in procs if p.live]
        if live:
            res[q] = live
    return res


def is_wrapper(p, qid, procs):
    return p.run == qid and p.wrap == qid and p.ppid not in {x.pid for x in procs}


def signal_proc(p, sig):
    """One signal through a pid file descriptor, only when the process still has the start time
    the scan read (a number Linux gave to another process is never hit)."""
    try:
        fd = os.pidfd_open(p.pid)
    except OSError:
        return False
    try:
        s = proc_stat(p.pid)
        if s is None or s[2] != p.start:
            return False
        signal.pidfd_send_signal(fd, sig)
        return True
    except OSError:
        return False
    finally:
        os.close(fd)


def _stamp(path):
    """The time in a control file the kill wrote (its mtime), or None."""
    try:
        return os.lstat(path).st_mtime
    except OSError:
        return None


def run_kill(qid, ctl, reason, term=5.0, kill=2.0, alone=2.0, budget=None):
    """End every process of run `qid`; True when nothing of the run is left.

    `<ctl>/killed` is written with the reason first (unless it is there); its time is the start
    of the kill, kept across ticks, so the phase does not start again on each call: SIGTERM to
    every process but the wrapper until `term` s after that start, SIGKILL after it, re-reading
    /proc every 0.2 s and signalling what is new. One call keeps going until `term` + `kill` s
    after the start and at least `kill` s of its own, or until `budget` s (the tick's share)
    are used; what is left is the next call's. The wrapper ends by itself once its last child is
    gone; only a wrapper seen alone for `alone` s (`<ctl>/alone` keeps when it was first seen
    alone, also across ticks) gets SIGKILL: stopped, it cannot reap or exit."""
    kf = os.path.join(ctl, "killed")
    af = os.path.join(ctl, "alone")
    if not os.path.lexists(kf):
        write_new(kf, f"{reason}\n")
    t0 = time.monotonic()
    started = _stamp(kf) or time.time()
    stop_at = t0 + budget if budget is not None else None
    sent = set()
    while True:
        procs = run_procs(proc_table(), {qid}).get(qid, [])
        live = [p for p in procs if p.live]
        if not live:
            return True
        now, mono = time.time(), time.monotonic()
        if stop_at is not None and mono >= stop_at:
            return False
        sig = signal.SIGTERM if now - started < term else signal.SIGKILL
        others = [p for p in live if not is_wrapper(p, qid, procs)]
        alone_t = None
        if others:
            if os.path.lexists(af):
                os.unlink(af)
            for p in others:
                if (p.pid, p.start, sig) not in sent:
                    signal_proc(p, sig)
                    sent.add((p.pid, p.start, sig))
        else:
            alone_t = _stamp(af)
            if alone_t is None:
                write_new(af, f"{L.now_iso()}\n")
                alone_t = _stamp(af) or now
            elif now - alone_t >= alone:
                for p in live:
                    signal_proc(p, signal.SIGKILL)
                gone = time.monotonic() + 1
                while time.monotonic() < gone:
                    if qid not in runs_alive({qid}):
                        return True
                    time.sleep(0.1)
                return False
        if now - started >= term + kill and mono - t0 >= kill and (
                alone_t is None or now - alone_t >= alone + 0.5):
            return False
        time.sleep(0.2)


@contextmanager
def launch_deadline(seconds):
    """Bound the body to `seconds` with SIGALRM (LaunchTimeout), then give the tick's own alarm
    back with the time it has left. When the tick's alarm is due sooner, it is the bound and
    nothing changes. With no alarm armed before, none is armed after."""
    left = signal.getitimer(signal.ITIMER_REAL)[0]
    if left and left <= seconds:
        yield
        return
    t0 = time.monotonic()

    def on_alarm(signum, frame):
        raise LaunchTimeout(f"launch not done in {seconds} s")

    old = signal.signal(signal.SIGALRM, on_alarm)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)
        if left:
            signal.setitimer(signal.ITIMER_REAL, max(left - (time.monotonic() - t0), 0.01))


def run_start(qid, run_dir, ctl, argv, env):
    """Start the wrapper for run `qid` detached and give it the start grant (D3b). Returns
    (Popen, note): note is None when the grant was given, else why not (the wrapper then
    reads end of file and exits 125 without starting the command). Raises OSError when Python
    cannot be started, LaunchTimeout at the launch deadline. The write end of the grant pipe
    is closed on every way out."""
    env = dict(env)
    env[RUN_ENV] = env[WRAP_ENV] = qid
    rfd, wfd = os.pipe()  # both ends close-on-exec; pass_fds hands the read end to the wrapper
    try:
        with launch_deadline(LAUNCH):
            try:
                p = subprocess.Popen(
                    [sys.executable, GPT_RUN, str(rfd), os.path.join(ctl, "out"),
                     os.path.join(ctl, "rc"), *argv],
                    cwd=run_dir, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, start_new_session=True, pass_fds=(rfd,),
                    preexec_fn=GPT_PREEXEC)
            finally:
                os.close(rfd)
            crash_point("before-gpt-grant")
            if proc_marks(p.pid) != (qid, qid):
                return p, f"wrapper {p.pid} not seen with its marker; no grant"
            s = proc_stat(p.pid)
            if s is None:
                return p, f"wrapper {p.pid} gone before the grant"
            fd = os.open(os.path.join(ctl, "started"),
                         os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
            try:
                os.write(fd, json.dumps({"pid": p.pid, "start": s[2], "t": L.now_iso()}).encode()
                         + b"\n")
                os.fsync(fd)
            finally:
                os.close(fd)
            try:
                os.write(wfd, b"g")
            except BrokenPipeError:
                return p, f"wrapper {p.pid} ended before the grant"
    finally:
        os.close(wfd)
    return p, None


def own_dir(parent, name, what):
    """`parent/name` as a new or empty real folder of this run. A link (wherever it points) or a
    non-folder there: PathError. A real folder with something in it: FolderUsed."""
    p = os.path.join(parent, name)
    try:
        os.mkdir(p, 0o755)
        return p
    except FileExistsError:
        pass
    if not stat.S_ISDIR(os.lstat(p).st_mode):
        raise PathError(f"{what} {p} is a link or not a folder")
    fd = os.open(p, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        used = os.listdir(fd)
    finally:
        os.close(fd)
    if used:
        raise FolderUsed(f"{what} exists")
    return p


def shared_dir(parent, name, root):
    """`parent/name`, made when missing; must be a real folder below `root` by real path."""
    p = os.path.join(parent, name)
    try:
        os.mkdir(p, 0o755)
    except FileExistsError:
        pass
    if not stat.S_ISDIR(os.lstat(p).st_mode) or not inside(p, root, strict=True):
        raise PathError(f"{p} is not a real folder below {root} (real path {os.path.realpath(p)})")
    return p


def read_small(path, limit=64):
    """The text of a small control file, or None when it is missing or unreadable."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except OSError:
        return None
    try:
        return os.read(fd, limit).decode("utf-8", "replace")
    except OSError:
        return None
    finally:
        os.close(fd)


def out_tail(path):
    """The last 20 lines of the last OUT_TAIL bytes of a run's out file, as one line."""
    try:
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(f.tell() - OUT_TAIL, 0))
            raw = f.read()
    except OSError:
        return ""
    return " | ".join(ln.strip() for ln in raw.decode("utf-8", "replace").splitlines()[-20:]
                      if ln.strip())


def read_result(path):
    """(bytes, None) of a run's review.md: a regular file, not a link, at most RESULT_MAX bytes,
    opened once; or (None, what is wrong). Opened without blocking (a named pipe or a device
    there must not hold the tick) and checked on the open descriptor."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None, "no review.md"
    except OSError as e:
        return None, f"review.md: {e.strerror or e}"
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            return None, "review.md is not a regular file"
        data = os.read(fd, RESULT_MAX + 1)
    except OSError as e:
        return None, f"review.md: {e.strerror or e}"
    finally:
        os.close(fd)
    if len(data) > RESULT_MAX:
        return None, "review.md over 1 MB"
    return data, None


class Tick:
    def __init__(self, cfg, env=None):
        self.cfg = cfg
        self.env = dict(os.environ if env is None else env)
        t = dict(TIMEOUTS)
        t.update(cfg.get("timeouts") or {})
        self.T = t
        self.now = L.now_dt().timestamp()
        self.by = L.by_tool("deliver")
        self.flow = L.load_flow()
        self.did = 0
        self.errors = []
        self.notes = []
        self.missing = []
        self.list = None
        self.bysid = {}
        self.byname = {}
        self.rstate_path = os.path.join(cfg.run, "deliver-state.json")
        self.rstate = read_json(self.rstate_path) or {}
        slots = cfg.get("slots") or {}
        self.claude_slots = int(slots.get("claude", 3))
        self.plan_slots = int(slots.get("plans", 2))
        self.budget = 3  # launches + wakes per tick
        self.used = {}   # rid -> full sid (or None): slots taken by this tick's launches, wakes
        self.gpt_root = cfg.get("gpt_root")
        self.gpt_sess = cfg.get("gpt_session", "gpt-rv")
        self.gpt_slots = int(slots.get("gpt", 2))
        self.gpt_alive = None  # pass A's answer for this tick: queue ids of live runs (None: unknown)
        self.gpt_used = 0      # GPT slot use in this tick (D8)

    # ------------------------------------------------------------ small helpers
    def commit(self, build):
        out = L.commit(self.cfg, build, self.by, wait=20)
        self.did += len(out.written)
        return out

    def safe(self, what, fn, *a):
        try:
            return fn(*a)
        except L.JflowError as e:
            self.errors.append(f"{what}: {e}")
        except OSError as e:
            self.errors.append(f"{what}: {e}")
        return None

    def esc(self, reason, ref, task=None, block=False, cause=""):
        return self.commit(lambda st: L.b_escalate(st, reason, ref, task=task, block=block,
                                                   cause=cause))

    def load(self):
        return L.load(self.cfg)

    def claude(self, *args, timeout, cwd=None):
        return run([self.cfg.claude_bin, *args], timeout, cwd=cwd, env=self.env)

    def stop_target(self, sid, timeout=None):
        """(row, short id, None) for `claude stop`, or (row, None, why not): the list read just
        now must show exactly one row with this full id, that row must have a short `id`, and
        that short id must name no other session (no other row has that id or a full id
        starting with it)."""
        lst, why = self.read_list(timeout)
        if lst is None:
            return None, None, f"list unreadable just before the stop ({why})"
        rows = [d for d in lst if d.get("sessionId") == sid]
        if len(rows) != 1:
            return None, None, f"{len(rows)} rows with the full id {sid}"
        short = rows[0].get("id")
        if not isinstance(short, str) or not short:
            return rows[0], None, "the row has no short id"
        others = [d for d in lst if d is not rows[0] and (
            d.get("id") == short or str(d.get("sessionId") or "").startswith(short))]
        if others:
            return rows[0], None, f"short id {short} also names {len(others)} other session(s)"
        return rows[0], short, None

    def stop_session(self, short, timeout=None):
        """`claude stop` takes the list's short `id`, not the full sessionId (sandbox C-3: the
        full id gives rc 0 and "No session matching"). That answer counts as a failure."""
        r = self.claude("stop", short, timeout=timeout or self.T["stop"])
        if r.rc == 0 and "no session matching" in f"{r.out}\n{r.err}".lower():
            return Res(1, r.out, r.err)
        return r

    def counter(self, group, key, inc=0):
        g = self.rstate.setdefault(group, {})
        g[key] = g.get(key, 0) + inc
        return g[key]

    def save_rstate(self):
        try:
            write_json(self.rstate_path, self.rstate)
        except OSError as e:
            self.errors.append(f"run state: {e}")

    # ------------------------------------------------------------ session list
    def read_list(self, timeout=None):
        r = self.claude("agents", "--json", "--all", timeout=timeout or self.T["agents"])
        if r.rc != 0:
            return None, f"claude agents rc {r.rc}"
        try:
            data = json.loads(r.out)
        except ValueError:
            return None, "claude agents output is not JSON"
        if not isinstance(data, list):
            return None, "claude agents output is not a list"
        return [d for d in data if isinstance(d, dict)], ""

    def index(self, lst):
        self.list = lst
        self.bysid = {d.get("sessionId"): d for d in lst if d.get("sessionId")}
        # names are global in `claude agents`; only sessions whose folder is under this
        # structure's roots count, so another sandbox's or a user's "plan-x" is never ours
        self.byname = {}
        for d in lst:
            if self.in_roots(d.get("cwd") or "/"):
                self.byname.setdefault(d.get("name"), []).append(d)

    def in_roots(self, path):
        return any(inside(path, r) for r in self.cfg.roots())

    def bad_folder(self, st, t, role, folder):
        """Why a task folder may not be used, or None: its work root must be a configured root
        and the folder's real path must sit below <root>/<role> (plan ids are not checked at
        registration in stage 1; an absolute id or a planted link would leave the root)."""
        root = self.root_of(st, t)
        if not root or not any(os.path.realpath(root) == os.path.realpath(r)
                               for r in self.cfg.roots()):
            return f"work root {root} is not a configured root"
        sub = os.path.join(root, "review" if t.type == "review" else role)
        if not inside(folder, sub, strict=True):
            return f"{folder} is not below {sub} (real path {os.path.realpath(folder)})"
        return None

    @staticmethod
    def expected_sids(st):
        """Full session ids the list must show: the last attempt with a sid of every task that is
        not closed, cancelled or back to registered (relaunch says the old one is gone)."""
        out = {}
        for t in st.tasks.values():
            if t.state in L.TERMINAL or t.state == "registered":
                continue
            sids = [a for a in t.attempts if a.get("sid")]
            if sids:
                out[sids[-1]["sid"]] = t.id
        # a launch whose line has the sid but no hook attempt yet: the list must show it too,
        # or a list that dropped the row would let the no-ack path launch a second session
        for r in st.open_reserves("launch"):
            sid = (r["launch"] or {}).get("sid")
            if sid:
                out.setdefault(sid, r["line"].get("task"))
        return out

    def trust(self, st, lst):
        if lst is None:
            return False, []
        have = {d.get("sessionId") for d in lst}
        missing = sorted(s for s in self.expected_sids(st) if s not in have)
        return not missing, missing

    # ------------------------------------------------------------ task facts
    def inactive(self, st, t):
        p = st.plan_of(t)
        if p and st.plans.get(t.plan, {}).get("status") in L.TERMINAL:
            return True
        if t.line.get("manual"):
            return True  # chief/idea registered themselves: never launched, never in a slot
        # hold is cleared by `release` in the fold (task, or the whole plan); legacy stays
        return bool(t.hold or t.legacy or st.plans.get(t.plan, {}).get("hold")
                    or (p or {}).get("legacy"))

    def session_of(self, t):
        a = [x for x in t.attempts if x.get("sid")]
        if not a:
            return None, None
        sid = a[-1]["sid"]
        return sid, self.bysid.get(sid)

    def root_of(self, st, t):
        return st.plan_of(t).get("work_root") or self.cfg.work_root

    # ============================================================ 1-2. guard
    def tick(self):
        st = self.load()
        if st.broken:
            first = st.broken[0][0]
            self.commit_broken(first)
            self.notes.append(f"ledger has {len(st.broken)} broken line(s); nothing done")
            return
        # GPT pass A before the list: an untrusted list does not hold up a deadline or a kill.
        # When it fails, no review starts (slot use is full) and every tracked run counts as
        # alive for this tick (gpt_alive stays None).
        n = self.safe("gpt reap", self.gpt_reap, st)
        self.gpt_used = self.gpt_slots if n is None else n
        lst, why = self.read_list()
        ok, missing = self.trust(st, lst)
        if not ok:
            self.missing = missing
            self.rstate["idle"] = {}  # "idle two ticks in a row" means two trusted ticks
            n = self.counter("suspect", "streak", 1)
            self.notes.append(f"session list not trusted ({why or 'missing ' + ','.join(missing)}),"
                              f" {n} tick(s) in a row; nothing launched, woken or stopped")
            if n >= SUSPECT_TICKS:
                ref = ",".join(missing) if missing else (why or "unknown")
                self.safe("escalate", self.esc, "session-list-suspect", ref, None, False,
                          why or f"missing {','.join(missing)}")
            return
        self.rstate["suspect"] = {"streak": 0}
        self.index(lst)
        prev = self.rstate.get("idle") or {}
        self.rstate["idle"] = {d["sessionId"]: prev.get(d["sessionId"], 0) + 1 for d in lst
                               if d.get("sessionId") and d.get("status") == "idle"}
        self.safe("tick_ledger", self.step_ledger)
        self.safe("reserves", self.step_reserves)
        self.safe("copies", self.step_copies)
        self.safe("flow", self.step_flow)
        self.safe("gpt", self.step_gpt)
        self.safe("results", self.step_results)
        # a task the results just moved out of review gets its held events now, so the wake
        # step below wakes the author once for the fix and the held note
        self.safe("events", self.on_events)
        self.safe("wakes", self.step_wakes)
        self.safe("launches", self.step_launches)
        self.safe("review stops", self.step_review_stops)

    def step_ledger(self):
        self.did += len(L.tick_ledger(self.cfg))

    def commit_broken(self, first):
        key = f"esc:ledger-broken:{first}"

        def build(st):
            return [L.ev("escalate", key, reason="ledger-broken", ref=str(first), task=None,
                         cause="broken line in the ledger; run jflow check")]
        try:
            out = L.commit(self.cfg, build, self.by, wait=20, allow_broken=True)
            self.did += len(out.written)
        except L.JflowError as e:
            self.errors.append(f"escalate: {e}")

    # ============================================================ 3. reservations
    def latest_launch(self, st, tid):
        rs = [r for r in st.reserves.values() if r["line"].get("task") == tid
              and r["line"].get("for", "launch") == "launch"]
        return rs[-1] if rs else None

    def step_reserves(self):
        st = self.load()
        for rid, r in list(st.reserves.items()):
            rl = r["line"]
            if rl.get("for", "launch") != "launch" or r["ack"]:
                continue
            t = st.tasks.get(rl.get("task"))
            if t is None or self.latest_launch(st, t.id) is not r:
                continue
            # a tick that died between the lines of one commit: fill in the rest (fixed keys)
            if r["expire"]:
                if t.state == "reserved":
                    self.safe("expire", self.expire_launch, rid, r["expire"].get("why") or "repair")
                continue
            if t.state == "registered" and f"{rid}:reserved" not in st.keys:
                self.safe("reserved", self.commit, lambda st2, rid=rid, tid=t.id: [
                    L.st_line(tid, "registered", "reserved", "launch reserved (repair)",
                              f"{rid}:reserved")] if st2.task(tid).state == "registered" else [])
            age = self.now - ts(rl)
            if age < ACK_WAIT:
                continue
            tid, name = rl.get("task"), rl.get("name")
            t = st.tasks.get(tid)
            if t is None:
                continue
            seen = self.byname.get(name) or []
            # the launch line's sid was seen in the list when it was written: never relaunch it
            attached = f"{rid}:attempt" in st.keys or bool((r["launch"] or {}).get("sid")) or any(
                a.get("name") == name and ts(a) >= ts(rl) for a in t.attempts)
            if seen or attached:
                if age >= STUCK:
                    self.safe("escalate", self.esc, "reserved-stuck", rid, tid, True,
                              f"{name}: no ack for {int(age // 60)} min "
                              f"(list: {','.join(d.get('state', '?') for d in seen) or 'absent'})")
                continue
            self.safe("expire", self.expire_launch, rid, "no-ack")

    def expire_launch(self, rid, why):
        def build(st):
            r = st.reserves.get(rid)
            if not r or r["ack"] or (r["expire"] and why != r["expire"].get("why")):
                return []
            rl = r["line"]
            tid = rl["task"]
            t = st.tasks[tid]
            if self.latest_launch(st, tid) is not r:
                return []
            lines = [L.ev("reserve-expire", f"{rid}:expire", rid=rid, task=tid, why=why)]
            cur = t.state
            if cur == "reserved":
                lines.append(L.st_line(tid, "reserved", "registered", why, f"{rid}:expire:state"))
                cur = "registered"
            if int(rl.get("try") or 1) >= TRIES:
                key = f"esc:no-ack-3:{tid}:{rid}"
                lines.append(L.ev("escalate", key, reason="no-ack-3", ref=rid, task=tid,
                                  cause=f"{TRIES} launches without an ack"))
                if cur not in L.TERMINAL + ("blocked",):
                    lines.append(L.st_line(tid, cur, "blocked", "no-ack-3", f"{key}:blocked"))
            return lines
        self.commit(build)

    def launch_void(self, st, tid, rid):
        """Why the launch reserved as `rid` must not go on (or, after `claude --bg`, must be
        undone), or None: the task ended, went on hold, its plan closed, or the reservation is
        no longer the task's open one (relaunch, expiry). Read under the ledger lock."""
        t, r = st.tasks.get(tid), st.reserves.get(rid)
        if t is None:
            return f"no task {tid}"
        if t.state in L.TERMINAL:
            return f"{tid} is {t.state}"
        if self.inactive(st, t):
            return f"{tid} is on hold or its plan is closed"
        if r is None or r["expire"] or self.latest_launch(st, tid) is not r:
            return "the reservation is no longer open"
        if t.state != "reserved" and not r["ack"]:
            return f"{tid} is {t.state}"
        return None

    def void_lines(self, st, tid, rid, why):
        """The reservation ends without a session: it does not count as a no-ack try for
        chief (no escalate), and a task still reserved goes back to registered."""
        r = st.reserves.get(rid)
        if r is None or r["expire"]:
            return []
        lines = [L.ev("reserve-expire", f"{rid}:expire", rid=rid, task=tid, why=why)]
        t = st.tasks.get(tid)
        if t is not None and t.state == "reserved":
            lines.append(L.st_line(tid, "reserved", "registered", why, f"{rid}:expire:state"))
        return lines

    def next_try(self, st, t):
        """1 + launch reservations of this task that expired since its last attempt or release."""
        since = max([ts(a) for a in t.attempts] + [ts(e) for e in t.evs("state")
                                                  if e.get("from") == "blocked"] + [0])
        n = 0
        for r in st.reserves.values():
            rl = r["line"]
            if rl.get("task") == t.id and rl.get("for", "launch") == "launch" and r["expire"] \
                    and ts(rl) >= since:
                n += 1
        return n + 1

    # ============================================================ copies
    def step_copies(self):
        """A possible copy of a woken session: another id with the woken attempt's name, or (a
        copy made by `--resume` gets an automatic title, seen by bundle B) any unknown id whose
        folder is that attempt's folder below a structure root, unless an open launch
        reservation is waiting for that folder's new session. Stage 1 never stops it (it may be
        a session the user opened there): one escalate with the full id, name and folder."""
        st = self.load()
        known = {a.get("sid") for t in st.tasks.values() for a in t.attempts if a.get("sid")}
        launching = {r["line"].get("name") for r in st.open_reserves("launch")}
        woken_names, woken_dirs = {}, {}
        for t in st.tasks.values():
            if t.evs("deliver"):
                for a in t.attempts:
                    if a.get("name"):
                        woken_names[a["name"]] = t.id
                    if a.get("cwd"):
                        woken_dirs[os.path.realpath(a["cwd"])] = t.id
        found = {}
        for name, tid in woken_names.items():
            for d in self.byname.get(name) or []:
                found.setdefault(d.get("sessionId"), (tid, f"second session named {name}"))
        for d in self.list or []:
            if not self.in_roots(d.get("cwd") or "/"):
                continue
            tid = woken_dirs.get(os.path.realpath(d.get("cwd") or "/"))
            if tid and d.get("name") not in launching:
                found.setdefault(d.get("sessionId"), (tid, f"unknown session {d.get('name')!r} "
                                                            f"in {d.get('cwd')}"))
        for sid, (tid, what) in found.items():
            if not sid or sid in known or f"esc:copy:{sid}" in st.keys:
                continue
            d = self.bysid.get(sid) or {}
            self.safe("escalate", self.esc, "copy", sid, tid, False,
                      f"{what}: session {sid} name {d.get('name')!r} folder {d.get('cwd')}; "
                      "not stopped (may be the user's); check and stop it by hand if it is a copy")

    # ============================================================ 5. flow
    def step_flow(self):
        st = self.load()
        for t in list(st.tasks.values()):
            if self.inactive(st, t):
                continue
            req = L.last_request(t) if t.state in ("review-requested", "in-review") else None
            if t.state == "review-requested" or (
                    req and t.state == "in-review" and f"{req['id']}:in-review" in st.keys):
                # in-review: a tick that died between the lines fills in the review tasks
                self.safe(f"request {t.id}", self.on_request, t.id)
        self.step_results()
        self.safe("events", self.on_events)
        self.safe("idle", self.on_idle)

    def step_results(self):
        st = self.load()
        for t in list(st.tasks.values()):
            if self.inactive(st, t):
                continue
            if t.state in ("in-review", "passed") or L.fix_msg_missing(st, t):
                self.safe(f"result {t.id}", self.on_result, t.id)

    def on_request(self, tid):
        st = self.load()
        t = st.task(tid)
        req = L.last_request(t)
        if req is None:
            return
        ctx = {"on": "request", "type": t.type, "risk": st.risk(t),
               "rejected_high_gt0": int(req.get("rejected_high") or 0) > 0}
        acts = L.flow_actions(self.flow, ctx)
        names = [a["action"] for a in acts]
        if not acts or any(n not in ("review_gpt", "review_claude") for n in names):
            reason = "judge-needed" if "judge" in names else "no-review-rule"
            self.esc(reason, req["id"], t.id, False,
                     "rejected high findings: chief judges (no judge session in stage 1)"
                     if reason == "judge-needed" else f"no review rule for {ctx}")
            return

        def build(st):
            t = st.task(tid)
            if L.last_request(t)["id"] != req["id"]:
                return []
            if t.state == "review-requested":
                lines = [L.st_line(tid, "review-requested", "in-review", "review started",
                                   f"{req['id']}:in-review")]
            elif t.state == "in-review" and f"{req['id']}:in-review" in st.keys:
                lines = []  # repair: only the review lines that are missing get written
            else:
                return []

            def mine(x):
                return str(x.line.get("key") or "").startswith(f"{req['id']}:rv:")
            n = len([x for x in st.tasks.values() if x.type == "review" and x.plan == t.plan
                     and not mine(x)])
            k = len([x for x in st.tasks.values() if x.type == "review" and x.parent == tid
                     and x.engine == "gpt" and not mine(x)])
            gone = {e.get("engine") for e in L.absent_of(t, req)}
            for i, a in enumerate(acts):
                if ("gpt" if a["action"] == "review_gpt" else "claude") in gone:
                    continue   # recorded absent meanwhile: no review task for that engine
                n += 1
                lines += self.review_lines(st, t, req, a, n, i, k)
                if a["action"] == "review_gpt":
                    k += 1
            return lines
        self.commit(build)

    def review_lines(self, st, t, req, a, n, i, k, key=None):
        gpt = a["action"] == "review_gpt"
        key = key or f"{req['id']}:rv:{i}"
        # a task line written by a tick that died before the rest keeps its id
        rtid = next((x.id for x in st.tasks.values() if x.line.get("key") == key),
                    f"{t.plan}.review.{n}")
        lines = [L.mk("task", key, task=rtid, plan=t.plan, type="review", role="review",
                      risk=st.risk(t), target=req.get("target"), input=[t.id], output="out/review.md",
                      parent=t.id, engine="gpt" if gpt else "claude", cross=a.get("cross", True),
                      model=a.get("model"), effort=a.get("effort"), hold=False, legacy=False,
                      req=req["id"])]
        if gpt:
            # one queue id per request: the task id, the round, a mark of this ledger (a
            # rehearsal and the real one share the gpt-rv queue) and a hash of the line key (two
            # task ids that read the same after dotless() never share an id or a result path)
            day = L.now_dt().strftime("%Y%m%d")
            h = hashlib.sha256(f"{t.id}\0{key}".encode()).hexdigest()[:6]
            mark = hashlib.sha256(os.path.realpath(self.cfg.data_root).encode()).hexdigest()[:4]
            qid = f"T-{day}-rv-{dotless(t.id)}-{k + 1}-{mark}{h}"
            result = f"reports/{L.now_dt():%Y-%m-%d}-{qid}.md"
            lines.append(L.mk("attempt", f"{key}:att", task=rtid, n=1, name=None, sid=None,
                              queue_id=qid, sent=False, engine="gpt", model=a.get("model"),
                              agent_type=None, cwd=None, source="deliver", result=result,
                              send_attempt=k + 1, author=t.id))
        return lines

    def on_result(self, tid):
        def build(st):
            # The fix-round limit and the decision read one ledger state (one transaction),
            # so a decision chief records while the tick runs cannot slip past the limit.
            # A blocked line already written by this request's escalate means chief released
            # the task: the decided fix goes out (one more round). An escalate event without
            # its blocked line (a commit cut after the first line) is retried, which writes
            # only the missing blocked line. The keys are the ones L.b_escalate builds.
            t = st.task(tid)
            req = L.last_request(t)
            if (t.state == "in-review" and req is not None and f"{req['id']}:fix" not in st.keys
                    and f"esc:fix-rounds:{req['id']}:blocked" not in st.keys
                    and L.can_pass(self.cfg, st, tid).why == "fix"
                    and len([e for e in t.evs("state") if e.get("to") == "fix"]) >= 2):
                return L.b_escalate(st, "fix-rounds", req["id"], task=tid, block=True,
                                    cause="more than two fix rounds; jflow release <task> sends "
                                          "this fix and allows one more round, jflow cancel "
                                          "ends the task")
            return L.b_on_result(self.cfg, st, tid)
        self.commit(build)

    def on_events(self):
        st = self.load()
        for o in list(st.lines):
            kind, e = o.get("kind"), o.get("ev")
            if kind == "answer":
                q = st.questions.get(o.get("qid"))
                if not q or q["line"].get("what") == "pr-go":
                    continue  # pr-go answers: jflowledger.tick_ledger
                self.on_event(st, o, {"on": "answer", "what": q["line"].get("what"),
                                      "value": o.get("value")}, q["line"].get("task"))
            elif kind == "event" and e in ("pr-event", "merged", "wake"):
                self.on_event(st, o, {"on": e, "next_pr": bool(o.get("next_pr"))}, o.get("task"))
            elif kind == "event" and e == "stop":
                if o.get("reason") in ("operator", "limit", "review-done"):
                    # chief's jflow stop; limit waits for the reset (on_idle); review-done is
                    # this script's stop of a finished review session (step_review_stops)
                    continue
                self.on_event(st, o, {"on": "stop", "reason": o.get("reason") or "unknown"},
                              o.get("task"))

    def on_event(self, st, o, ctx, tid):
        t = st.tasks.get(tid or "")
        if t is None or t.state in L.TERMINAL or f"{o['id']}:flow" in st.keys:
            return
        if self.held(t, ctx) and f"{o['id']}:hold" in st.keys:
            return  # held, already recorded: no line until the task leaves review
        out = self.commit(lambda st2: self.event_lines(st2, o, dict(ctx), tid))
        if any(ln.get("ev") == "hold" for ln in out.written):
            self.notes.append(f"{t.id}: event {o['id']} held, task in review")

    @staticmethod
    def held(t, ctx):
        """A chief event-add event (wake) waits while its task is in review: no flow line and
        no message, so jflow inbox, the Stop hook and the wake step do not see it yet; the next
        tick looks again (no `:flow` key). A task blocked during review stays held."""
        return ctx.get("on") in L.EVENT_ADD_EVS and L.in_review_hold(t)

    def event_lines(self, st, o, ctx, tid):
        t = st.tasks.get(tid)
        if t is None or t.state in L.TERMINAL:
            return []
        if self.held(t, ctx):
            if f"{o['id']}:hold" in st.keys:
                return []
            return [L.ev("hold", f"{o['id']}:hold", task=t.id, cause=o["id"],
                         why="task in review")]
        ctx.update(type=t.type, risk=st.risk(t), engine=t.engine or "claude", state=t.state,
                   hold=bool(t.hold or st.plan_of(t).get("hold")) and not t.evs("release"),
                   legacy=bool(t.legacy or st.plan_of(t).get("legacy")))
        acts = L.flow_actions(self.flow, ctx)
        lines = []
        for a in acts:
            act = a["action"]
            if act == "wake":
                lines.append(L.b_msg(t.id, t.role, o.get("text") or ctx["on"], f"{o['id']}:msg",
                                     file=o.get("file")))
            elif act == "escalate":
                if ctx.get("legacy") and ctx.get("engine") == "gpt":
                    lines += L.b_escalate(st, "legacy-gpt-event", t.id, task=t.id,
                                          cause=a.get("reason", ""))
                elif ctx["on"] == "stop":
                    lines += L.b_escalate(st, f"stop-{ctx.get('reason')}", o["id"], task=t.id,
                                          block=True, cause=a.get("reason", ""))
                else:
                    lines += L.b_escalate(st, "flow", o["id"], task=t.id, cause=a.get("reason", ""))
            elif act == "close_note":
                lines += L.b_escalate(st, "close-note", o["id"], task=t.id,
                                      cause=f"{t.id}: {ctx['on']}; close the plan when done")
            elif act == "pass_check" and t.state == "in-review":
                lines += L.b_on_result(self.cfg, st, t.id).lines
        lines.append(L.ev("flow", f"{o['id']}:flow", task=t.id, cause=o["id"],
                          actions=[a["action"] for a in acts]))
        return lines

    def on_idle(self):
        st = self.load()
        lim = read_json(os.path.join(self.cfg.run, "limits.json")) or {}
        for t in list(st.tasks.values()):
            if self.inactive(st, t):
                continue
            if t.state == "active":
                sid, d = self.session_of(t)
                if not d or not ended(d):
                    continue
                prog = [e for e in t.events if e.get("ev") not in NO_PROGRESS_EVS
                        and (e.get("by") or {}).get("who") != "deliver"] + t.attempts
                last = max(prog, key=ts) if prog else None
                if not last or self.now - ts(last) < IDLE:
                    continue
                nudges = [m for m in st.msgs.values() if m["line"].get("task") == t.id
                          and str(m["line"].get("key", "")).endswith(":nudge")
                          and ts(m["line"]) >= ts(last)]
                if not nudges:
                    self.commit(lambda st2, t=t, last=last: [L.b_msg(
                        t.id, t.role, "write STATE, then jflow wait or jflow request",
                        f"{t.id}:{last['id']}:nudge")])
                elif self.now - ts(nudges[-1]["line"]) >= IDLE:
                    self.esc("idle-no-progress", nudges[-1]["line"]["eid"], t.id, False,
                             "no progress 10 min after a nudge")
            elif t.state == "stopped-limit":
                stop = t.last("stop")
                if not stop:
                    continue
                reset = None
                for k in ("five_hour", "seven_day"):
                    r = when(((lim.get(k) or {}).get("resets_at")))
                    if r and r > ts(stop):
                        reset = max(reset or 0, r)
                reset = reset or ts(stop) + LIMIT_RESET
                if self.now >= reset:
                    self.commit(lambda st2, t=t, stop=stop: [L.b_msg(
                        t.id, t.role, "usage limit reset; continue", f"{stop['id']}:limit-wake")])

    # ============================================================ 6. GPT reviews, one process each
    def gpt_base(self):
        return os.path.join(self.gpt_root or "", self.gpt_sess)

    def gpt_ctl(self, qid):
        return os.path.join(self.cfg.run, "gpt-run", qid)

    @staticmethod
    def gpt_records(st):
        """queue id -> (review task, its gpt-run line), in ledger order."""
        out = {}
        for o in st.lines:
            if o.get("kind") == "event" and o.get("ev") == "gpt-run":
                rt = st.tasks.get(o.get("task"))
                if rt is not None:
                    out.setdefault(o.get("queue_id"), (rt, o))
        return out

    def tracked(self, st):
        """The runs the reaper looks at: a gpt-run line and no `ended` file."""
        return {q: v for q, v in self.gpt_records(st).items()
                if not os.path.lexists(os.path.join(self.gpt_ctl(q), "ended"))}

    def run_alive(self, qid):
        """Pass A's answer for this tick. A run killed in this tick still counts as alive until a
        later tick finds it over (writes `ended`); unknown (pass A failed) counts as alive."""
        if os.path.lexists(os.path.join(self.gpt_ctl(qid), "ended")):
            return False
        return self.gpt_alive is None or qid in self.gpt_alive

    def gpt_reap(self, st):
        """Pass A: `ended` for the runs that are over; kill the runs past their deadline or whose
        review is closed or cancelled or whose author is cancelled, whatever the hold. Returns
        the number of live runs, the base of this tick's slot use."""
        recs = self.tracked(st)
        if not recs:
            self.gpt_alive = set()
            return 0
        alive = runs_alive(set(recs))
        for qid, (rt, line) in recs.items():
            ctl = self.gpt_ctl(qid)
            if qid not in alive:
                os.makedirs(ctl, exist_ok=True)
                write_new(os.path.join(ctl, "ended"), f"{L.now_iso()}\n")
                continue
            author = st.tasks.get(rt.parent)
            limit = self.T["gpt_review"]
            why = None
            if self.now - ts(line) >= limit:
                why = f"timeout after {int(limit)} s"
            elif rt.state in L.TERMINAL or (author is not None and author.state == "cancelled"):
                why = "cancelled"
            if why:
                left = signal.getitimer(signal.ITIMER_REAL)[0]
                # half of what the tick has left, so a kill that cannot finish leaves time for
                # the other runs and steps; the next tick goes on from the kept start
                gone = run_kill(qid, ctl, why, budget=left / 2 if left else None)
                self.notes.append(f"gpt {qid}: killed ({why})" if gone else
                                  f"gpt {qid}: a process is left after the kill ({why}); "
                                  "it keeps its slot and the next tick kills again")
        self.gpt_alive = set(alive)
        return len(alive)

    def step_gpt(self):
        """Pass B: start waiting reviews within the slots and record the runs that ended."""
        st = self.load()
        for rt in list(st.tasks.values()):
            if rt.type != "review" or rt.engine != "gpt":
                continue
            if f"{rt.id}:gpt-failed" in st.keys and f"{rt.id}:fallback" not in st.keys \
                    and f"esc:gpt-review-failed:{rt.id}" not in st.keys \
                    and f"{rt.id}:absent" not in st.keys:
                # a tick died after the failure line (the review may be closed already): the
                # follow-up (a substitute Claude review or the escalate) is filled in
                self.safe(f"gpt {rt.id}", self.gpt_failed, rt.id, "repair")
                continue
            if rt.state in L.TERMINAL:
                continue
            author = st.tasks.get(rt.parent)
            if author is None or author.state == "cancelled" or self.inactive(st, author):
                continue
            if any(e.get("ev") == "result" and e.get("review") == rt.id for e in st.lines):
                if f"{rt.id}:result:state" not in st.keys:  # a tick died after the result line
                    self.safe(f"close {rt.id}", self.commit, lambda st2, rt=rt: [
                        L.st_line(rt.id, st2.task(rt.id).state, "closed", "gpt result",
                                  f"{rt.id}:result:state")]
                        if st2.task(rt.id).state not in L.TERMINAL else [])
                continue
            att = [a for a in rt.attempts if a.get("queue_id")]
            if not att:
                continue
            self.safe(f"gpt {rt.id}", self.gpt_one, rt.id, att[-1])

    def gpt_one(self, rtid, att):
        """The first row of the table in docs/gpt-review.md that matches this review."""
        st = self.load()
        rt = st.task(rtid)
        qid = att["queue_id"]
        if f"{qid}:run" not in st.keys:
            if f"{rtid}:gpt-failed" in st.keys:
                self.gpt_failed(rtid, "repair")
                return
            models = self.cfg.get("gpt_models") or {}
            mid = models.get(rt.model) if isinstance(models, dict) else None
            if not mid:
                self.gpt_failed(rtid, f"no model id for {rt.model}")
                return
            if not re.match(r"^[a-z]+$", str(rt.effort or "")):
                self.gpt_failed(rtid, "bad effort")
                return
            if self.gpt_used >= self.gpt_slots:
                self.notes.append(f"gpt slots full ({qid} waits)")
                return
            try:
                self.gpt_start(st, rt, st.task(rt.parent), att, mid)
            except LaunchTimeout:
                self.notes.append(f"gpt launch timeout {qid}; the next ticks record the outcome")
            return
        if self.run_alive(qid):
            return
        ctl = self.gpt_ctl(qid)
        killed = read_small(os.path.join(ctl, "killed"), 400)
        if killed is not None:
            self.gpt_failed(rtid, killed.strip() or "killed")
            return
        rc = (read_small(os.path.join(ctl, "rc")) or "").strip()
        if not re.fullmatch(r"-?[0-9]+", rc):
            started = os.path.lexists(os.path.join(ctl, "started"))
            self.gpt_failed(rtid, "process lost (no exit status)" if started
                            else "process lost (not started)")
            return
        if int(rc) != 0:
            tail = out_tail(os.path.join(ctl, "out"))
            kind = "limit" if re.search(r"usage limit|rate limit", tail, re.I) else f"exit {rc}"
            if rc == "127":
                kind += " (codex_bin not found)"
            self.gpt_failed(rtid, f"{kind}: {tail[-200:]}" if tail else kind)
            return
        data, what = read_result(os.path.join(self.gpt_base(), "runs", qid, "review.md"))
        hdr = parse_header(data.decode("utf-8", "replace")) if data is not None else None
        want = L.target_word(rt.target)
        if data is not None and hdr is None:
            what = "header unreadable"
        elif hdr is not None and hdr[2] != want:
            what = f"target {hdr[2]}, want {want}"
        elif hdr is not None and hdr[0] == "pass" and hdr[1] > 0:
            what = f"verdict pass with open_high {hdr[1]}"
        if what:
            self.gpt_failed(rtid, f"no valid result file ({what})")
            return
        self.gpt_done(rtid, qid, att, data, hdr)

    def gpt_start(self, st, rt, author, att, model_id):
        """Row 3: body, folders, the gpt-run line, then the wrapper and its grant."""
        qid = att["queue_id"]
        try:
            body = self.write_body(st, rt, author, qid, att)
        except PathError as e:
            self.esc("path-outside-root", qid, author.id, False, f"not started: {e}")
            return
        base = self.gpt_base()
        if not self.gpt_root or not os.path.isdir(base):
            self.gpt_failed(rt.id, f"cannot make the run folder: {base} is missing")
            return
        try:
            runs = shared_dir(base, "runs", base)
            shared_dir(base, "reports", base)
            ctlp = shared_dir(self.cfg.run, "gpt-run", self.cfg.data_root)
            rdir = own_dir(runs, qid, "run folder")
            ctl = own_dir(ctlp, qid, "control folder")
        except PathError as e:
            self.esc("path-outside-root", qid, author.id, False, f"not started: {e}")
            return
        except FolderUsed as e:
            self.gpt_failed(rt.id, str(e))
            return
        except OSError as e:
            self.gpt_failed(rt.id, f"cannot make the run folder: {e}")
            return
        crash_point("after-gpt-run-folder")
        argv = [self.cfg.get("codex_bin") or "codex", "exec", "-m", model_id,
                "-c", f"model_reasoning_effort={rt.effort}",
                "-c", "sandbox_workspace_write.exclude_slash_tmp=true",
                "-c", "sandbox_workspace_write.exclude_tmpdir_env_var=true",
                "-s", "workspace-write", "-C", rdir, "--skip-git-repo-check",
                GPT_PROMPT.format(body=body)]
        self.commit(lambda st2: [] if f"{qid}:run" in st2.keys else [L.ev(
            "gpt-run", f"{qid}:run", task=rt.id, queue_id=qid, model=rt.model,
            model_id=model_id, effort=rt.effort, folder=rdir)])
        self.gpt_used += 1
        crash_point("after-gpt-run-line")
        try:
            p, note = run_start(qid, rdir, ctl, argv, self.env)
        except OSError as e:
            self.gpt_failed(rt.id, f"cannot start the wrapper: {e}")
            return
        self.notes.append(f"gpt {qid}: {note}" if note else f"gpt {qid}: started (pid {p.pid})")
        crash_point("after-gpt-spawn")

    def result_path(self, rel):
        """Where a result goes: the real path of its folder, which must be a real folder inside
        <gpt_root>/<session>, joined with its own name, which is never resolved (a link there
        is replaced by the file, never followed). None when it is outside or not a name."""
        if not rel:
            return None
        base = self.gpt_base()
        p = rel if os.path.isabs(rel) else os.path.join(base, rel)
        parent, name = os.path.split(os.path.normpath(p))
        if name in ("", ".", "..") or not inside(parent, base):
            return None
        return os.path.join(os.path.realpath(parent), name)

    def write_body(self, st, rt, author, qid, att):
        n = rt.id.rsplit(".", 1)[-1]
        d = os.path.join(self.cfg.data_root, "packets", author.id, n)
        pk = os.path.join(self.cfg.data_root, "packets")
        if not inside(d, pk, strict=True):
            raise PathError(f"packet folder {d} is outside {pk}")
        os.makedirs(d, exist_ok=True)
        if not inside(d, pk, strict=True):  # again, now that it exists (a planted link)
            raise PathError(f"packet folder {d} is outside {pk} (real path {os.path.realpath(d)})")
        p = os.path.join(d, "body.md")
        tgt = rt.target or {}
        folder = L.task_dir(self.cfg, st, author)
        if L.is_doc(tgt):
            what = f"- Document: {os.path.join(folder, tgt['doc'])} (sha256/16 {tgt.get('fp')})"
        else:
            what = (f"- Code: {os.path.join(folder, 'repo')} (read only), base {tgt.get('base')}, "
                    f"head {tgt.get('head')}; review `git diff {tgt.get('base')}...{tgt.get('head')}`")
        jh = os.path.normpath(os.path.join(HERE, ".."))
        text = (f"Review of {author.id} ({author.type}, risk {st.risk(author)}), request {qid}. "
                "One pass, then stop.\n"
                f"Read:\n{what}\n{goal_lines(st, author)}"
                f"- Rules: {os.path.join(jh, 'docs', 'review-rules.md')}\n"
                f"- Instructions: {os.path.join(jh, 'templates', 'gpt-reviewer.md')}\n"
                f"Do:\n1. Write the result as `./review.md` in the current folder (the only place "
                f"you may write). Its first three lines are exactly:\n"
                f"   verdict: pass|fix\n   open_high: <number>\n   target: {L.target_word(tgt)}\n"
                f"2. {SEVERITY_LINE}\n"
                f"3. Then the findings, most severe first. Do not edit the reviewed files.\n"
                "4. When the review cannot be done (a path is missing, the fingerprint or head "
                "does not match), write no result file, say why in your last message and stop.\n"
                + rounds_section(author, rt.line.get("req")))
        write_new(p, text)
        return p

    def gpt_done(self, rtid, qid, att, data, hdr):
        """Row 7: copy the result bytes to the attempt's `result` path (replacing what is there),
        then the result line and the close."""
        st = self.load()
        rt = st.task(rtid)
        path = self.result_path(att.get("result") or f"reports/{qid}.md")
        if path is None:
            self.gpt_failed(rtid, "no valid result file (result path outside the GPT folder)")
            return
        tmp = os.path.join(os.path.dirname(path), f".{os.path.basename(path)}.{os.getpid()}.tmp")
        try:
            # rename replaces the entry itself: a link at the name is replaced, never followed
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o644)
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            os.replace(tmp, path)
        except OSError as e:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            self.gpt_failed(rtid, f"cannot publish the result to {path}: {e.strerror or e}")
            return
        verdict, oh, _ = hdr

        def build(st):
            rt = st.task(rtid)
            if any(e.get("ev") == "result" and e.get("review") == rtid for e in st.lines):
                return []
            if L.review_is_absent(st, rt):   # recorded absent meanwhile: its result does not count
                return []
            lines = [L.ev("result", f"{rtid}:result", task=rt.parent, review=rtid, verdict=verdict,
                          open_high=oh, target=rt.target, file=path, req=rt.line.get("req"),
                          cross=rt.line.get("cross", True), queue_id=qid)]
            if rt.state not in L.TERMINAL:
                lines.append(L.st_line(rtid, rt.state, "closed", "gpt result",
                                       f"{rtid}:result:state"))
            return lines
        self.commit(build)

    def gpt_failed(self, rtid, why):
        """GPT review cannot be had: normal risk -> a Claude review with cross false; high ->
        a review-absent line (the request is decided on the other reviewer's result), or the
        escalate when no other reviewer is left. Never while the run of this review is alive."""
        st = self.load()
        att = [a for a in st.task(rtid).attempts if a.get("queue_id")]
        qid = att[-1]["queue_id"] if att else None
        if qid and f"{qid}:run" in st.keys and self.run_alive(qid):
            return

        def build(st):
            rt = st.task(rtid)
            author = st.task(rt.parent)
            # a repair of an interrupted write keeps the reason of the stored failure line
            why_ = next((e.get("why") for e in st.lines if e.get("key") == f"{rtid}:gpt-failed"), why)
            lines = [L.ev("gpt-review-failed", f"{rtid}:gpt-failed", task=rtid, why=why_)]
            if rt.state not in L.TERMINAL:
                lines.append(L.st_line(rtid, rt.state, "closed", why_, f"{rtid}:gpt-failed:state"))
            acts = L.flow_actions(self.flow, {"on": "gpt-review-failed", "risk": st.risk(author)})
            for a in acts:
                if a["action"] == "review_claude":
                    req = {"id": rt.line.get("req") or rtid, "target": rt.target}
                    lines.append(L.ev("review-substitute", f"{rtid}:substitute", task=author.id,
                                      req=req["id"], **{"from": "gpt", "to": "claude"},
                                      why=f"gpt review {rtid} failed: {why_}"))
                    n = len([x for x in st.tasks.values() if x.type == "review"
                             and x.plan == author.plan
                             and x.line.get("key") != f"{rtid}:fallback"]) + 1
                    lines += self.review_lines(st, author, req, a, n, 0, 0, key=f"{rtid}:fallback")
                    continue
                rq = L.request_by_id(author, rt.line.get("req"))
                left = [e for e in L.need_of(st, author, rq) if e != "gpt"] if rq else []
                if a["action"] == "review_absent" and left:
                    lines.append(L.ev("review-absent", f"{rtid}:absent", task=author.id,
                                      req=rq["id"], engine="gpt", why=why_, review=rtid))
                else:
                    lines += L.b_escalate(st, "gpt-review-failed", rtid, task=author.id,
                                          cause=f"{why_}; no other reviewer is left for the request")
            return lines
        self.commit(build)

    # ============================================================ 7. wakes
    def slot_use(self, st):
        """Claude slots in use, counted once per full session id: our sessions the tick's list
        shows working, open reservations, and what this tick launched or woke (a SessionStart
        ack may close a reservation before the list shows the new session)."""
        names = {a.get("name") for t in st.tasks.values() if not t.line.get("manual")
                 for a in t.attempts if a.get("name")}
        names.discard("chief")
        rid_sid = {}
        for t in st.tasks.values():
            for a in t.attempts:
                k = a.get("rid") or str(a.get("key") or "").rsplit(":attempt", 1)[0]
                if k and a.get("sid"):
                    rid_sid[k] = a["sid"]
        rid_sid.update({r: x for r, x in self.used.items() if x})
        ids = {d.get("sessionId") for n in names for d in self.byname.get(n) or []
               if holds_slot(d)}
        for r in st.open_reserves():
            rl = r["line"]
            if rl.get("name") != "chief":
                ids.add(rl.get("sid") or rid_sid.get(rl["rid"]) or f"rid:{rl['rid']}")
        for rid, sid in self.used.items():
            ids.add(sid or rid_sid.get(rid) or f"rid:{rid}")
        ids.discard(None)
        return len(ids)

    def step_wakes(self):
        st = self.load()
        for r in st.open_reserves("wake"):
            rl = r["line"]
            if self.now - ts(rl) >= WAKE_ACK:
                self.safe("expire wake", self.expire_wake, rl["rid"], rl.get("sid"), rl.get("task"))
        st = self.load()
        tasks = {}
        for eid, m in st.msgs.items():
            if m["done"] or m["drop"]:
                continue
            tasks.setdefault(m["line"].get("task"), []).append(eid)
        for tid, eids in tasks.items():
            t = st.tasks.get(tid)
            if t is None or t.state in L.TERMINAL or t.state == "blocked" or self.inactive(st, t):
                continue
            self.safe(f"wake {tid}", self.wake_one, tid)

    def wake_one(self, tid):
        st = self.load()
        t = st.task(tid)
        cur = None
        drops = []
        pend = []
        for eid, m in st.msgs.items():
            ml = m["line"]
            if ml.get("task") != tid or m["done"] or m["drop"]:
                continue
            tg = ml.get("target") or {}
            if not m["ack"] and (tg.get("head") or tg.get("fp")):
                cur = cur or L.current_target(self.cfg, st, t)
                if L.msg_stale(tg, cur):
                    drops.append(L.ev("msg-drop", f"{eid}:drop", task=tid, eid=eid, why="stale"))
                    continue
            pend.append(m)
        if drops:
            self.commit(lambda st2: drops)
        if not pend:
            return
        sid, d = self.session_of(t)
        if sid is None:
            if (t.engine or "claude") == "gpt" or t.state != "registered":
                self.esc("no-recipient", tid, tid, False,
                         f"{len(pend)} event(s) for a task without a Claude session")
            return  # registered: the launch step starts it and jflow inbox shows the events
        if d is None:
            return  # the trusted list always has it (tick guard); nothing to do
        state = d.get("state")
        oldest = min(ts(m["line"]) for m in pend)
        if d.get("status") is not None:
            # status rows (the real list; plan question answered by stage1-plan 11-28 04:0x):
            # busy -> never hit; busy and blocked for 10 min (a permission prompt?) -> escalate;
            # idle -> wake only when idle two ticks in a row and the session stopped itself
            if not ended(d):
                if state == "blocked" and self.now - oldest >= STUCK:
                    self.esc("session-blocked", f"{sid}:{pend[0]['line']['eid']}", tid, False,
                             "session busy and blocked with events waiting for 10 min")
                return
            if (self.rstate.get("idle") or {}).get(sid, 0) < 2:
                self.notes.append(f"{tid}: {sid[:8]} idle for one tick; wake waits for a second")
                return
        elif state == "blocked":  # rows without a status: the plan's reading of blocked
            if self.now - oldest >= STUCK:
                self.esc("session-blocked", f"{sid}:{pend[0]['line']['eid']}", tid, False,
                         "session blocked with events waiting for 10 min")
            return
        elif not ended(d):  # working, busy
            return
        # every row form (idle status rows, and done/stopped rows without a status, which is
        # how a session idle for long lists): woken only after its own stop line
        opened = L.unresolved_effects(st, tid)
        if opened:
            # an external effect began and was neither done nor resolved: whatever the session
            # wrote last, a stop could cut it; never stop, escalate once
            self.esc("open-effect", f"{sid}:{opened[0]}", tid, False,
                     f"events waiting, but effect {opened[0]} is open; not stopped, not woken")
            return
        last = self.stopped_itself(st, sid, t)
        if last is not True:
            # ended without a stop line (a session waiting on a background command, say):
            # never hit; after 10 min of that, escalate once
            if self.now - (last or 0) >= STUCK:
                self.esc("idle-not-stopped", f"{sid}:{pend[0]['line']['eid']}", tid, False,
                         "session ended its turn with events waiting, but its last line is not "
                         "wait/request/close/msg-ack; not woken")
            return
        if any(r["line"].get("sid") == sid for r in st.open_reserves("wake")):
            return  # a wake is in flight; step_wakes expires it after WAKE_ACK
        unacked = [m for m in pend if not m["ack"]]
        rewake = []
        for m in pend:
            if not m["ack"]:
                continue
            since = ts(m["ack"])
            after = [x for x in m["delivers"] if ts(x) > since]
            if not after:
                if self.now - since >= IDLE:
                    rewake.append(m)
            elif self.now - max(ts(x) for x in after) >= IDLE:
                self.esc("msg-not-done", m["line"]["eid"], tid, False,
                         "event received but not handled after a second wake")
        if unacked:
            last_del = max((ts(x) for m in unacked for x in m["delivers"]), default=0)
            if last_del and self.now - last_del < MSG_ACK:
                return
            worst = max(len(m["delivers"]) for m in unacked)
            if worst >= TRIES:
                self.esc("no-ack-3", unacked[0]["line"]["eid"], tid, False,
                         f"{worst} wakes without msg-ack")
                return
        elif not rewake:
            return
        send = unacked + rewake
        if self.budget <= 0 or self.slot_use(st) >= self.claude_slots:
            self.notes.append(f"wake {tid}: no slot")
            return
        self.wake(t, sid, [m["line"]["eid"] for m in send], d,
                  {m["line"]["eid"]: bool(m["ack"]) for m in send})

    def expire_wake(self, rid, sid, tid):
        st = self.load()
        n = sum(1 for r in st.reserves.values() if r["line"].get("for") == "wake"
                and r["line"].get("sid") == sid and r["expire"]
                and r["expire"].get("why") == "no-wake-ack") + 1

        def build(st):
            r = st.reserves.get(rid)
            if not r or r["wake_ack"] or r["expire"]:
                return []
            lines = [L.ev("reserve-expire", f"{rid}:expire", rid=rid, task=tid, sid=sid,
                          why="no-wake-ack")]
            if n >= TRIES:
                lines += L.b_escalate(st, "no-wake-ack", sid, task=tid,
                                      cause=f"{n} wakes without wake-ack")
            return lines
        self.commit(build)

    def stopped_itself(self, st, sid, t):
        """True when the session's own last ledger line says it stopped: wait, request (a
        question asked with `jflow request question` is its question line), close, msg-ack, or the
        StopFailure hook's stop line. Only lines written after the session's last wake-ack (or,
        before any wake, its attempt line) count: a stop line serves one wake, the next wake
        needs a new one. Otherwise the time of that line (or of the wake-ack or attempt) for
        the escalate. Other lines the hooks write for it (attempt, ack, wake-ack) and state
        lines are not its own."""
        own, since, _ = L.own_lines(st, sid)
        if own:
            last = own[-1]
            if L.is_stop_line(last, SELF_STOP_EVS + ("stop",)):
                return True
            return ts(last)
        return since

    def still_wakeable(self, t, sid, eids, seen, row):
        """Why the wake decided on the tick's list must not go on, or None: the row read just
        before the stop must still be idle (status rows) or ended, and the task, its last
        attempt and the events must be as they were."""
        if row.get("status") is not None and seen.get("status") is not None:
            if row.get("status") != "idle":
                return f"status now {row.get('status')}/{row.get('state')}"
        elif not ended(row):
            return f"state now {row.get('state')}"
        st = self.load()
        t2 = st.tasks.get(t.id)
        if t2 is None or t2.state != t.state:
            return f"task state now {t2.state if t2 else 'gone'}"
        if self.session_of(t2)[0] != sid:
            return "the task has a newer attempt"
        if any(r["line"].get("sid") == sid for r in st.open_reserves("wake")):
            return "a wake is already in flight"
        left = [e for e in eids if e in st.msgs and not st.msgs[e]["done"]
                and not st.msgs[e]["drop"]]
        if len(left) != len(eids):
            return "events handled meanwhile"
        return None

    def wake(self, t, sid, eids, seen, acks):
        att = [a for a in t.attempts if a.get("sid") == sid][-1]
        name, cwd = att.get("name"), att.get("cwd")
        if not cwd or not self.in_roots(cwd):
            self.esc("path-outside-root", f"{t.id}:{sid}", t.id, False,
                     f"not woken: folder {cwd} is not below a structure root")
            return
        row, short, why = self.stop_target(sid)
        if short is None:
            self.notes.append(f"wake {t.id}: no stop ({why})")
            if row is not None or "rows with the full id" in why:
                self.esc("stop-target", sid, t.id, False, f"not stopped, not woken: {why}")
            return
        why = self.still_wakeable(t, sid, eids, seen, row)
        if why:
            self.notes.append(f"wake {t.id}: held ({why})")
            return
        rid = L.new_id("R")
        tries = 1 + sum(1 for r in self.load().reserves.values()
                        if r["line"].get("for") == "wake" and r["line"].get("sid") == sid)

        def build(st):
            # again under the ledger lock: the decision was made on an earlier read
            t2 = st.tasks.get(t.id)
            if t2 is None or t2.state != t.state or self.session_of(t2)[0] != sid:
                return []
            if self.stopped_itself(st, sid, t2) is not True or L.unresolved_effects(st, t.id):
                return []  # it wrote a checkpoint (or began an effect) since: not stopped now
            for e in eids:
                m = st.msgs.get(e)
                if m is None or m["done"] or m["drop"] or bool(m["ack"]) != acks.get(e):
                    return []
            if any(r["line"].get("sid") == sid for r in st.open_reserves("wake")):
                return []
            return [L.ev("reserve", f"{rid}:reserve", rid=rid, name=name, task=t.id, sid=sid,
                         eids=eids, **{"try": tries, "for": "wake"})]
        if not self.commit(build).written:
            self.notes.append(f"wake {t.id}: held (the ledger changed before the reservation)")
            return
        self.budget -= 1
        self.used[rid] = sid
        pid = row.get("pid")
        r = self.stop_session(short)
        confirmed, seen_txt = False, "not read"
        if r.rc == 0:
            deadline = time.monotonic() + self.T["stop_confirm"]
            while True:
                lst, _why = self.read_list()
                ok, _ = self.trust(self.load(), lst)
                d = {x.get("sessionId"): x for x in lst or []}.get(sid)
                seen_txt = "list not trusted" if not ok else (d.get("state") if d else "absent")
                # resuming while a process of the session runs makes a copy (seen by bundle B):
                # the pid listed before the stop must be gone and the re-read row must show no
                # live pid
                live = [x for x in (pid, (d or {}).get("pid")) if x and proc_alive(x)]
                if ok and d and d.get("state") in STOPPED and live:
                    seen_txt = f"{d.get('state')}, pid {live[0]} still running"
                if ok and d and d.get("state") in STOPPED and not live:
                    confirmed = True
                    break
                if time.monotonic() >= deadline:
                    break
                time.sleep(1)
        if not confirmed:
            why = f"claude stop rc {r.rc}; list after stop: {seen_txt}"

            def build(st):
                return [L.ev("reserve-expire", f"{rid}:expire", rid=rid, task=t.id, sid=sid,
                             why="stop-unconfirmed")] + L.b_escalate(
                    st, "stop-unconfirmed", sid, task=t.id, block=True, cause=why)
            self.commit(build)
            return
        text = (f"jflow: wake {rid}, {len(eids)} events ({', '.join(eids)}). Run jflow inbox, handle "
                f"each, then jflow handled <eid>. No worktree.")
        rr = self.claude("--bg", "--resume", sid, text, timeout=self.T["resume"], cwd=cwd)
        self.commit(lambda st: [L.ev("deliver", f"{rid}:deliver", task=t.id, rid=rid, eids=eids,
                                     sid=sid, rc=rr.rc, **{"try": tries})])

    # ============================================================ 8. launches
    def limit_gate(self):
        lim = read_json(os.path.join(self.cfg.run, "limits.json"))
        floor = float(self.cfg.get("limit_floor_pct", 15))
        if isinstance(lim, dict):
            lt = when(lim.get("t"))
            if lt and self.now - lt < LIMIT_FRESH:
                for k in ("five_hour", "seven_day"):
                    used = (lim.get(k) or {}).get("used_percentage")
                    if isinstance(used, (int, float)) and 100 - used < floor:
                        return f"limit: {k} {used}% used (floor {floor}%)"
        ls = read_json(os.path.join(self.cfg.run, "limit-stop.json"))
        if isinstance(ls, dict) and when(ls.get("t")):
            st0 = when(ls.get("t"))
            reset = st0 + LIMIT_RESET
            if isinstance(lim, dict):
                for k in ("five_hour", "seven_day"):
                    r = when((lim.get(k) or {}).get("resets_at"))
                    if r and r > st0:
                        reset = max(reset, r)
            if self.now < reset:
                return f"limit stop until {time.strftime('%H:%M', time.localtime(reset))}"
        return None

    def plans_in_progress(self, st):
        out = set()
        for pid, p in st.plans.items():
            pl = p["line"]
            if p["status"] in L.TERMINAL or pl.get("legacy") or pl.get("hold"):
                continue
            for tid in p["tasks"]:
                t = st.tasks[tid]
                if t.state not in OPEN_PLAN_STATES:
                    continue
                if t.state == "waiting" and str((t.last("wait") or {}).get("reason", "")).startswith("dep"):
                    continue
                out.add(pid)
        return out

    def step_launches(self):
        st = self.load()
        cands = []
        order = {pid: i for i, pid in enumerate(st.plans)}
        reserved = {r["line"].get("task") for r in st.open_reserves("launch")}
        for t in st.tasks.values():
            if t.state != "registered" or self.inactive(st, t) or (t.engine or "claude") == "gpt":
                continue
            if t.id in reserved:
                continue  # an open launch reservation (its state line may be missing): no second
            if t.role == "chief":
                continue
            deps = st.plan_of(t).get("deps") or []
            if any(st.plans.get(d, {}).get("status") != "closed" for d in deps):
                continue
            po = st.plan_of(t).get("order")
            cands.append(((po if isinstance(po, (int, float)) else 1e9), order.get(t.plan, 0), t.id))
        if not cands:
            return
        gate = self.limit_gate()
        if gate:
            self.notes.append(f"no launch: {gate}")
            return
        for _, _, tid in sorted(cands):
            if self.budget <= 0:
                break
            st = self.load()
            t = st.task(tid)
            if t.state != "registered" or any(r["line"].get("task") == tid
                                              for r in st.open_reserves("launch")):
                continue
            if self.slot_use(st) >= self.claude_slots:
                self.notes.append("no launch: claude slots full")
                break
            busy = self.plans_in_progress(st)
            if t.plan not in busy and len(busy) >= self.plan_slots:
                self.notes.append(f"no launch for {tid}: plan slots full")
                continue
            self.safe(f"launch {tid}", self.launch, tid)

    def launch_spec(self, st, t):
        role = t.role or t.type
        root = self.root_of(st, t)
        n = len(t.attempts) + 1
        if t.type == "review":
            base = f"{t.plan}-{t.id.rsplit('.', 1)[-1]}"
            folder = os.path.join(root, "review", base)
            name = f"review-{base}"
        else:
            folder = os.path.join(root, role, t.plan)
            name = f"{role}-{t.plan}"
        if n > 1:
            name += f"-{n}"
        rel = [e for e in t.evs("relaunch") if ts(e) >= max([ts(a) for a in t.attempts] + [0])]
        model = (rel[-1].get("model") if rel else None) or t.model
        return role, folder, name, n, model

    def write_task_md(self, st, t, folder, role, n):
        p = st.plan_of(t)
        repo = p.get("repo") or {}
        os.makedirs(folder, exist_ok=True)
        if not inside(folder, self.root_of(st, t), strict=True):
            raise PathError(f"{folder} left the work root while it was made")
        if t.type == "review":
            for sub in ("in", "out"):
                d = os.path.join(folder, sub)
                if os.path.islink(d):
                    raise PathError(f"{d} is a link")
                os.makedirs(d, exist_ok=True)
                if os.path.islink(d) or not inside(d, folder, strict=True):
                    raise PathError(f"{d} is not below {folder} (real path {os.path.realpath(d)})")
            author = st.tasks.get(t.parent)
            tgt = t.target or {}
            adir = L.task_dir(self.cfg, st, author) if author else ""
            what = (os.path.join(adir, tgt["doc"]) if L.is_doc(tgt)
                    else f"{os.path.join(adir, 'repo')} base {tgt.get('base')} head {tgt.get('head')}")
            write_new(os.path.join(folder, "in", "REQUEST.md"),
                      f"# Review request\n\n- Author task: {t.parent}\n- Target: {what}\n"
                      f"{goal_lines(st, author)}"
                      f"- Target word for the header: {L.target_word(tgt)}\n"
                      f"- Risk: {st.risk(t)}  Cross-vendor: {t.line.get('cross', True)}\n"
                      + rounds_section(author, t.req))
            text = (f"# Task {t.id}\n\n- Plan: {t.plan}  Role: review  Attempt: {n}\n"
                    f"- Review {t.parent}; the request is in ./in/REQUEST.md (read only).\n"
                    f"- Output: ./out/review.md, first three lines `verdict: pass|fix`, "
                    f"`open_high: <n>`, `target: {L.target_word(tgt)}`.\n"
                    f"- {SEVERITY_LINE}\n"
                    f"- Then `jflow result --verdict ... --open-high ... --file out/review.md`.\n\n"
                    "Run `jflow inbox` first. Report only through `jflow`. Write only under ./out.\n")
        else:
            text = (f"# Task {t.id}\n\n- Plan: {t.plan}  Role: {role}  Attempt: {n}\n"
                    f"- Goal: {p.get('goal')}\n- Done when: {'; '.join(p.get('done_when') or [])}\n"
                    f"- Paths you may change: {', '.join(p.get('paths') or [])}\n"
                    f"- Inputs: {', '.join(t.input or []) or '-'}\n- Output: {t.output or '-'}\n"
                    f"- Repo: {repo.get('url') or '-'} (base {repo.get('base') or '-'}); "
                    "clone into ./repo. No worktree.\n\nRun `jflow inbox` first. Report only through `jflow`.\n")
        write_new(os.path.join(folder, "TASK.md"), text)

    def launch(self, tid):
        st = self.load()
        t = st.task(tid)
        role, folder, name, n, model = self.launch_spec(st, t)
        if self.byname.get(name):
            self.notes.append(f"no launch for {tid}: a session named {name} is in the list")
            return
        why = self.bad_folder(st, t, role, folder)
        if why:
            self.esc("path-outside-root", tid, tid, False, f"not launched: {why}")
            return
        tries = self.next_try(st, t)
        try:
            self.write_task_md(st, t, folder, role, n)
        except PathError as e:
            self.esc("path-outside-root", tid, tid, False, f"not launched: {e}")
            return
        why = self.bad_folder(st, t, role, folder)  # again, now that the folder exists
        if why:
            self.esc("path-outside-root", tid, tid, False, f"not launched: {why}")
            return
        rid = L.new_id("R")

        def build(st):
            t = st.task(tid)
            if t.state != "registered" or any(r["line"].get("task") == tid
                                              for r in st.open_reserves("launch")):
                return []
            return [L.ev("reserve", f"{rid}:reserve", rid=rid, name=name, task=tid,
                         **{"try": tries, "for": "launch"}),
                    L.st_line(tid, "registered", "reserved", f"launch try {tries}",
                              f"{rid}:reserved")]
        if not self.commit(build).written:
            return
        self.budget -= 1
        crash_point("after-reserve")
        # Read again right before the session starts: a cancel, close, hold or relaunch may
        # have landed since the reserve lines. The check and the expiry are one commit.
        void = []

        def recheck(st):
            why = self.launch_void(st, tid, rid)
            if not why:
                return []
            void.append(why)
            return self.void_lines(st, tid, rid, f"not launched: {why}")
        self.commit(recheck)
        if void:
            self.notes.append(f"no launch for {tid}: {void[0]}")
            return
        if t.type == "review":
            prompt = (f"Task {tid}. Read ./TASK.md and ./in/REQUEST.md. Write only under ./out. "
                      "Do not create a worktree. Run jflow inbox first.")
        else:
            prompt = (f"Task {tid}. Read ./TASK.md, then ./STATE.md if it exists. Work in this folder; "
                      "clone into ./repo. Do not create a worktree. Run jflow inbox first.")
        args = ["--bg", "--agent", f"jflow-{role}", "-n", name]
        if model:
            args += ["--model", model]
        args += [str(x) for x in (self.cfg.get("launch_extra_args") or [])]
        self.used[rid] = None
        r = self.claude(*args, prompt, timeout=self.T["bg"], cwd=folder)
        sid = self.launched_sid(name, folder, rid, r.out) if r.rc == 0 else None
        self.used[rid] = sid
        lines = [L.ev("launch", f"{rid}:launch", rid=rid, task=tid, name=name, rc=r.rc,
                      sid=sid, **{"try": tries},
                      model=model, cwd=folder, out=(r.out or r.err or "").strip()[:200])]

        def record(st):
            # the launch line is always written (it is what happened); when the task ended
            # while claude was starting, the reservation is expired in the same commit, so
            # the new session finds nothing to attach to
            why = self.launch_void(st, tid, rid)
            if not why:
                return lines
            void.append(why)
            return lines + self.void_lines(st, tid, rid, f"launched, then void: {why}")
        self.commit(record)
        if void:
            self.used.pop(rid, None)
            self.notes.append(f"launch of {tid} void: {void[0]}")
            if r.rc in (0, "timeout"):
                self.stop_launched(tid, rid, name, sid, void[0])
            return
        if r.rc not in (0, "timeout"):
            self.used.pop(rid, None)
            self.expire_launch(rid, "launch-failed")

    def stop_launched(self, tid, rid, name, sid, why):
        """Stop the session this tick just started for a task that ended meanwhile. Only that
        session: the full id from the list, stopped by its short id. Anything unsure is left
        running and escalated once for chief to stop by hand."""
        cause = "the launch line has no session id"
        if sid:
            _row, short, cause = self.stop_target(sid)
            if short is not None:
                r = self.stop_session(short)
                if r.rc == 0:
                    self.commit(lambda st: [L.ev("stop", f"{rid}:void-stop", task=tid, sid=sid,
                                                 short_id=short, reason="operator",
                                                 raw=f"launch void: {why}")])
                    return
                cause = f"claude stop rc {r.rc}"
        self.esc("stop-unconfirmed", sid or rid, tid, False,
                 f"{name} was launched for a task that ended meanwhile ({why}) and could not be "
                 f"stopped: {cause}; stop it by hand")

    def launched_sid(self, name, folder, rid, out=""):
        """The full session id of the session just launched as `name` in `folder`: the one live
        list entry whose id no other attempt has (the SessionStart hook may already have attached
        it to this reservation) and, when `claude --bg` printed a short id, that starts with it.
        None when the list does not show exactly one (then jflow inbox does not attach and the
        no-ack path escalates)."""
        known = {a.get("sid") for t in self.load().tasks.values() for a in t.attempts
                 if a.get("rid") != rid and a.get("key") != f"{rid}:attempt"}
        m = re.search(r"backgrounded\W+([0-9a-f]{8})\b", out or "")
        short = m.group(1) if m else ""
        for _ in range(3):
            r = self.claude("agents", "--json", "--all", timeout=self.T["agents"])
            try:
                data = json.loads(r.out) if r.rc == 0 else None
            except ValueError:
                data = None
            if isinstance(data, list):
                hits = [d.get("sessionId") for d in data if isinstance(d, dict)
                        and d.get("name") == name and d.get("state") in LIVE
                        and os.path.realpath(d.get("cwd") or "/") == os.path.realpath(folder)
                        and d.get("sessionId") and d.get("sessionId") not in known
                        and d.get("sessionId").startswith(short)]
                if len(hits) == 1:
                    return hits[0]
                if len(hits) > 1:
                    self.notes.append(f"{name}: {len(hits)} new sessions with that name")
                    return None
            time.sleep(1)
        self.notes.append(f"{name}: launched session not in the list; no sid on the launch line")
        return None

    # ============================================================ 9. review session stops
    def step_review_stops(self):
        """Stop a Claude review session once its result line is in the ledger (D11): when its row
        shows the turn ended, or STUCK after the result line if still busy. At most two tries
        per tick, each call under REVIEW_STOP; the candidates rotate from the one after the
        task tried last, so a stop that always hangs keeps no other from its turn."""
        st = self.load()
        results = {}
        for o in st.lines:
            if o.get("kind") == "event" and o.get("ev") == "result" and o.get("review"):
                results.setdefault(o["review"], o)
        fails = self.rstate.get("review_stop") or {}
        order = list(st.tasks)
        cands = [t for t in st.tasks.values() if t.type == "review"
                 and (t.engine or "claude") == "claude" and t.id in results
                 and f"{t.id}:review-stop" not in st.keys and fails.get(t.id, 0) < TRIES]
        last = self.rstate.get("review_stop_last")
        if last in st.tasks:
            pos = order.index(last)
            cands = ([t for t in cands if order.index(t.id) > pos]
                     + [t for t in cands if order.index(t.id) <= pos])
        tries = 0
        for t in cands:
            if tries >= 2:
                break
            sid, row = self.session_of(t)
            if not sid or row is None or row.get("state") == "stopped" \
                    or not row.get("pid") or not proc_alive(row.get("pid")):
                continue  # nothing to stop
            if not ended(row) and self.now - ts(results[t.id]) < STUCK:
                continue  # still busy: wait
            self.rstate["review_stop_last"] = t.id  # saved by the heartbeat, also after a cut
            tries += 1
            fresh, short, why = self.stop_target(sid, timeout=REVIEW_STOP)
            if short is not None and (
                    fresh.get("state") == "stopped" or not fresh.get("pid")
                    or not proc_alive(fresh.get("pid"))
                    or (not ended(fresh) and self.now - ts(results[t.id]) < STUCK)):
                continue  # the fresh row: nothing to stop, or busy again; no stop, no failure
            if short is None:
                if why.startswith("list unreadable"):
                    self.notes.append(f"review stop {t.id}: {why}; no try counted")
                    break  # the next read would wait as long
                self.review_stop_failed(t, sid, why)
                continue
            r = self.stop_session(short, timeout=REVIEW_STOP)
            if r.rc != 0:
                self.review_stop_failed(t, sid, f"claude stop rc {r.rc}")
                continue
            self.commit(lambda st2, t=t, sid=sid, short=short: [] if f"{t.id}:review-stop"
                        in st2.keys else [L.ev("stop", f"{t.id}:review-stop", task=t.id, sid=sid,
                                               short_id=short, reason="review-done",
                                               raw="review result recorded")])

    def review_stop_failed(self, t, sid, why):
        n = self.counter("review_stop", t.id, 1)
        self.notes.append(f"review stop {t.id}: {why} ({n}/{TRIES})")
        if n >= TRIES:
            self.safe("escalate", self.esc, "stop-unconfirmed", sid, t.id, False,
                      f"review session {sid} of {t.id} not stopped after its result after "
                      f"{TRIES} tries ({why}); stop it by hand")

    # ============================================================ 10. heartbeat
    def heartbeat(self, error=None):
        hb = {"t": L.now_iso(), "did": self.did, "errors": self.errors + ([error] if error else []),
              "notes": self.notes[-20:], "suspect": (self.rstate.get("suspect") or {}).get("streak", 0),
              "missing": self.missing}
        try:
            write_json(os.path.join(self.cfg.run, "deliver.heartbeat"), hb)
        except OSError:
            pass
        self.save_rstate()
        return hb


def _num(v, lo=0):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v >= lo


def check_config(cfg):
    """The parts of the config this script uses, checked before anything is created."""
    for k in ("data_root", "work_root"):
        v = cfg.get(k)
        if not isinstance(v, str) or not os.path.isabs(v):
            return f"{k} must be an absolute path"
    rr = cfg.get("rehearsal_roots", [])
    if not isinstance(rr, list) or not all(isinstance(x, str) and os.path.isabs(x) for x in rr):
        return "rehearsal_roots must be a list of absolute paths"
    v = cfg.get("gpt_root")
    if v is not None and (not isinstance(v, str) or not os.path.isabs(v)):
        return "gpt_root must be an absolute path"
    for k, d in (("claude_bin", "claude"), ("codex_bin", "codex")):
        if not isinstance(cfg.get(k, d), str) or not cfg.get(k, d):
            return f"{k} must be a command name or path"
    gs = cfg.get("gpt_session", "gpt-rv")
    if not isinstance(gs, str) or not re.match(r"^[A-Za-z0-9_-]+$", gs):
        return "gpt_session must be a plain name"
    if v is not None and inside(cfg.get("data_root"), os.path.join(v, gs)):
        return "data_root must not be inside <gpt_root>/<gpt_session> (the reviews write there)"
    gm = cfg.get("gpt_models", {})
    name = re.compile(r"^[A-Za-z0-9._-]+$")
    if not isinstance(gm, dict) or not all(isinstance(k, str) and isinstance(x, str)
                                           and name.match(k) and name.match(x)
                                           for k, x in gm.items()):
        return "gpt_models must map plain names to plain model ids"
    slots = cfg.get("slots", {})
    if not isinstance(slots, dict) or set(slots) - {"plans", "claude", "gpt"} or not all(
            isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in slots.values()):
        return "slots must be {plans: int >= 0, claude: int >= 0, gpt: int >= 0}"
    to = cfg.get("timeouts", {})
    if not isinstance(to, dict) or set(to) - set(TIMEOUTS) or not all(
            _num(v, 1) for v in to.values()):
        return f"timeouts must map {sorted(TIMEOUTS)} to numbers >= 1"
    ex = cfg.get("launch_extra_args", [])
    if not isinstance(ex, list) or not all(isinstance(x, str) for x in ex):
        return "launch_extra_args must be a list of strings"
    if not _num(cfg.get("limit_floor_pct", 15)):
        return "limit_floor_pct must be a number"
    return None


def main(argv):
    if len(argv) < 2 or argv[1] not in ("tick",):
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    try:
        cfg = L.load_config()
    except L.ConfigMissing:
        return 0
    if cfg.get("enabled") is not True:  # only JSON true turns it on ("false" is a string)
        return 0
    bad = check_config(cfg)
    if bad:  # before the run folder or the lock exists: a bad config does nothing at all
        print(f"deliver: config {cfg.path}: {bad}; nothing done", file=sys.stderr)
        return 2
    try:
        os.makedirs(cfg.run, exist_ok=True)
        fd = os.open(os.path.join(cfg.run, "deliver.lock"), os.O_RDWR | os.O_CREAT, 0o644)
    except OSError as e:
        print(f"deliver: run folder {cfg.run}: {e.strerror or e}; nothing done", file=sys.stderr)
        return 1
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        return 0
    try:
        tk = Tick(cfg)
    except Exception as e:  # noqa: BLE001 - one line, never a traceback every minute
        os.close(fd)
        print(f"deliver: {type(e).__name__}: {e}; nothing done", file=sys.stderr)
        return 1

    def on_alarm(signum, frame):
        raise TickTimeout(f"tick cut at {tk.T['tick']} s")

    signal.signal(signal.SIGALRM, on_alarm)
    signal.alarm(int(tk.T["tick"]))
    err = None
    try:
        tk.tick()
    except TickTimeout as e:
        cut = cut_current()
        err = str(e) + (f"; killed {', '.join(cut)} (outcome unknown, reconciled next tick)"
                        if cut else "")
    except Exception as e:  # noqa: BLE001 - the heartbeat must say what went wrong
        err = f"{type(e).__name__}: {e}"
    finally:
        signal.alarm(0)
        tk.heartbeat(err)
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
    if err:
        print(f"deliver: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
