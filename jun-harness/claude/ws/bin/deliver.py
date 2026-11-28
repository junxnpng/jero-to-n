#!/usr/bin/env python3
"""ws delivery script (plan 4): one tick launches, wakes and routes reviews from the ledger.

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
  3. ledger-only work of wsledger.tick_ledger (answers -> wake messages, moved heads).
  4. launch reservations without an ack (180 s): relaunch only when the name was never seen
     and no attempt attached (three tries), escalate when the session sits for 10 min.
  5. flow table: review requests -> review tasks, results -> pass check, events, answers,
     stops, idle sessions, limit resets.
  6. GPT reviews through the queue tools (queue id first, reconcile with the queue before and
     after sending, a detached gpt_wait per queued item).
  7. wakes: one per recipient per tick, only for a session idle two trusted ticks in a row
     whose own last line is wait/request/close/msg-ack. Just before `claude stop` the list is
     read again: the row must still be idle and its short id must name it alone. Resume only
     after a re-read list shows it done/stopped with no live pid; anything else escalates and
     resumes nothing. Possible copies are escalated, never stopped.
  8. new launches within the slots (counted once per full session id, this tick's included),
     the usage-limit gate, and task folders whose real path is below the role's root.
  9. run/deliver.heartbeat.

Every ledger line goes through wsledger.commit with a fixed key, so a tick that died anywhere
can be run again and only fills in what is missing. A command whose outcome is unknown
(timeout) is not repeated; the next tick reconciles first.
"""
import fcntl
import glob
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import time

sys.dont_write_bytecode = True  # never leave __pycache__ in the installed (dist) tree
HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import wsledger as L  # noqa: E402

TIMEOUTS = {"agents": 15, "bg": 30, "stop": 30, "resume": 30, "gpt_send": 40, "tick": 55,
            "stop_confirm": 10}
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
    """Tests: WS_TEST_DELIVER_CRASH=<name> kills the tick at that point."""
    if os.environ.get("WS_TEST_DELIVER_CRASH") == name:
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


def pid_alive(pid, needle):
    try:
        with open(f"/proc/{int(pid)}/cmdline", "rb") as f:
            cmd = f.read().replace(b"\0", b" ").decode("utf-8", "replace")
    except (OSError, ValueError):
        return False
    return needle in cmd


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


def parse_header(path):
    """The first three lines of a review result -> (verdict, open_high, target) or None."""
    try:
        with open(path, encoding="utf-8") as f:
            head = [f.readline().strip() for _ in range(3)]
    except OSError:
        return None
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


class PathError(L.WsError):
    """A folder or file would land outside the root it belongs to."""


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
        self.gpt_tools = cfg.get("gpt_tools")

    # ------------------------------------------------------------ small helpers
    def commit(self, build):
        out = L.commit(self.cfg, build, self.by, wait=20)
        self.did += len(out.written)
        return out

    def safe(self, what, fn, *a):
        try:
            return fn(*a)
        except L.WsError as e:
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

    def stop_target(self, sid):
        """(row, short id, None) for `claude stop`, or (row, None, why not): the list read just
        now must show exactly one row with this full id, that row must have a short `id`, and
        that short id must name no other session (no other row has that id or a full id
        starting with it)."""
        lst, why = self.read_list()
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

    def stop_session(self, short):
        """`claude stop` takes the list's short `id`, not the full sessionId (sandbox C-3: the
        full id gives rc 0 and "No session matching"). That answer counts as a failure."""
        r = self.claude("stop", short, timeout=self.T["stop"])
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
    def read_list(self):
        r = self.claude("agents", "--json", "--all", timeout=self.T["agents"])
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
        self.safe("wakes", self.step_wakes)
        self.safe("launches", self.step_launches)

    def step_ledger(self):
        self.did += len(L.tick_ledger(self.cfg))

    def commit_broken(self, first):
        key = f"esc:ledger-broken:{first}"

        def build(st):
            return [L.ev("escalate", key, reason="ledger-broken", ref=str(first), task=None,
                         cause="broken line in the ledger; run ws check")]
        try:
            out = L.commit(self.cfg, build, self.by, wait=20, allow_broken=True)
            self.did += len(out.written)
        except L.WsError as e:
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
            if t.state in ("in-review", "passed") and not self.inactive(st, t):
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
            for i, a in enumerate(acts):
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
        st = self.load()
        t = st.task(tid)
        if t.state == "in-review":
            v = L.can_pass(self.cfg, st, tid)
            if v.why == "fix":
                fixes = [e for e in t.evs("state") if e.get("to") == "fix"]
                last = [r for _, r in v.results if r.get("verdict") != "pass"][-1]
                if len(fixes) >= 2 and f"{last['id']}:fix" not in st.keys:
                    self.esc("fix-rounds", last["id"], tid, True, "more than two fix rounds")
                    return
        self.commit(lambda st: L.b_on_result(self.cfg, st, tid))

    def on_events(self):
        st = self.load()
        for o in list(st.lines):
            kind, e = o.get("kind"), o.get("ev")
            if kind == "answer":
                q = st.questions.get(o.get("qid"))
                if not q or q["line"].get("what") == "pr-go":
                    continue  # pr-go answers: wsledger.tick_ledger
                self.on_event(st, o, {"on": "answer", "what": q["line"].get("what"),
                                      "value": o.get("value")}, q["line"].get("task"))
            elif kind == "event" and e in ("pr-event", "merged", "wake"):
                self.on_event(st, o, {"on": e, "next_pr": bool(o.get("next_pr"))}, o.get("task"))
            elif kind == "event" and e == "stop":
                if o.get("reason") in ("operator", "limit"):
                    continue  # chief's ws stop; limit waits for the reset (on_idle)
                self.on_event(st, o, {"on": "stop", "reason": o.get("reason") or "unknown"},
                              o.get("task"))

    def on_event(self, st, o, ctx, tid):
        t = st.tasks.get(tid or "")
        if t is None or t.state in L.TERMINAL or f"{o['id']}:flow" in st.keys:
            return
        self.commit(lambda st2: self.event_lines(st2, o, dict(ctx), tid))

    def event_lines(self, st, o, ctx, tid):
        t = st.tasks.get(tid)
        if t is None or t.state in L.TERMINAL:
            return []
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
                        t.id, t.role, "write STATE, then ws wait or ws request",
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

    # ============================================================ 6. GPT
    def qfile(self):
        return os.path.join(self.gpt_root or "", self.gpt_sess, "queue.md")

    def queue_item(self, qid):
        """The item with this id in queue.md or queue-archive/*.md: {tag, header, result, meta}
        or None. meta is the `- from: .. · reply: .. · task: .. · attempt: ..` line of
        gpt_send.sh as a dict."""
        q = self.qfile()
        files = [q] + sorted(glob.glob(os.path.join(os.path.dirname(q), "queue-archive", "*.md")))
        for p in files:
            try:
                with open(p, encoding="utf-8", errors="replace") as f:
                    rows = f.read().splitlines()
            except OSError:
                continue
            for i, ln in enumerate(rows):
                if ln.startswith(f"## {qid} "):
                    m = re.match(r"^## \S+ \[([a-z]+)", ln)
                    res, meta = None, {}
                    for nx in rows[i + 1:]:
                        if nx.startswith("## "):
                            break
                        if nx.startswith("- result:") and res is None:
                            res = nx.split(":", 1)[1].strip()
                        elif nx.startswith("- from:") and not meta:
                            for part in nx[2:].split("\u00b7"):
                                k, sep, v = part.partition(":")
                                if sep:
                                    meta[k.strip()] = v.strip()
                    return {"tag": m.group(1) if m else "", "header": ln, "result": res,
                            "meta": meta}
        return None

    def gpt_env(self):
        e = dict(self.env)
        if self.gpt_root:
            e["GPT_ROOT"] = self.gpt_root
        return e

    def step_gpt(self):
        st = self.load()
        for rt in list(st.tasks.values()):
            if rt.type != "review" or rt.engine != "gpt":
                continue
            if f"{rt.id}:gpt-failed" in st.keys and f"{rt.id}:fallback" not in st.keys \
                    and f"esc:gpt-review-failed:{rt.id}" not in st.keys:
                # a tick died after the failure line (the review may be closed already): the
                # follow-up (a substitute Claude review or the escalate) is filled in
                self.safe(f"gpt {rt.id}", self.gpt_failed, rt.id, "repair")
                continue
            if rt.state in L.TERMINAL:
                continue
            author = st.tasks.get(rt.parent)
            if author is None or self.inactive(st, author):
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
        st = self.load()
        rt = st.task(rtid)
        author = st.task(rt.parent)
        qid = att["queue_id"]
        item = self.queue_item(qid)
        if item is None:
            if f"{rtid}:gpt-failed" in st.keys:
                self.gpt_failed(rtid, "repair")  # fills in what a dead tick left out
                return
            rec = read_json(os.path.join(self.cfg.run, f"{self.gpt_sess}.model")) or {}
            want = (str(rt.model or "").lower(), str(rt.effort or "").lower())
            have = (str(rec.get("model") or "").lower(), str(rec.get("effort") or "").lower())
            if want != have:
                self.esc("gpt-model-differs", qid, author.id, False,
                         f"window record {have[0] or '-'} {have[1] or '-'}, review wants "
                         f"{want[0]} {want[1]}; chief relaunches the window and runs ws gpt-window set")
                return
            try:
                body = self.write_body(st, rt, author, qid, att)
            except PathError as e:
                self.esc("path-outside-root", qid, author.id, False, f"not sent: {e}")
                return
            self.counter("gpt_send", qid, 1)
            r = run([os.path.join(self.gpt_tools or "", "gpt_send.sh"), self.gpt_sess, qid, body,
                     "--from", "deliver", "--task", author.id, "--attempt", self.send_attempt(att),
                     "--result", att.get("result") or f"reports/{qid}.md"],
                    self.T["gpt_send"], env=self.gpt_env())
            crash_point("after-gpt-send")
            item = self.queue_item(qid)
            if item is None:
                if "no tmux pane" in (r.err or ""):
                    k = self.counter("no_pane", qid, 1)
                    self.notes.append(f"{qid}: no GPT window ({k}/3)")
                    if k >= 3:
                        self.gpt_failed(rtid, "no tmux pane three times")
                elif r.rc == "timeout":
                    self.notes.append(f"{qid}: gpt_send timed out before queueing; reconcile next tick")
                else:
                    self.esc("gpt-send-failed", qid, author.id, False,
                             f"gpt_send rc {r.rc}: {(r.err or r.out).strip()[:200]}")
                return
        why = self.not_ours(item, author, att)
        if why:  # never taken as this review's item: someone else's request with this id
            self.esc("gpt-queue-mismatch", qid, author.id, False, f"queue item {qid}: {why}")
            return
        if f"{qid}:sent" not in st.keys:
            self.commit(lambda st2: [L.ev("gpt-sent", f"{qid}:sent", task=rtid, queue_id=qid,
                                          tag=item["tag"], attempt=self.send_attempt(att))])
        tag = item["tag"]
        if tag in ("queued", "running"):
            if tag == "running":
                self.commit(lambda st2: [L.ev("gpt-running", f"{qid}:ack", task=rtid, queue_id=qid)])
            self.ensure_waiter(rtid, author.id, qid)
        elif tag == "done":
            self.gpt_done(rtid, qid, item)
        elif tag == "failed":
            out = ""
            try:
                with open(os.path.join(self.cfg.run, "gpt", f"{qid}.out"), encoding="utf-8") as f:
                    out = f.read()
            except OSError:
                pass
            if "limit" in item["header"].lower() or "limit" in out.lower():
                self.gpt_failed(rtid, "failed: limit")
            else:
                self.esc("gpt-failed", qid, author.id, False, item["header"][:200])
        else:
            self.esc("gpt-blocked" if tag == "blocked" else "gpt-tag", qid, author.id, False,
                     item["header"][:200])

    @staticmethod
    def send_attempt(att):
        """The --attempt given to gpt_send.sh, fixed in the ledger when the review was made."""
        return str(att.get("send_attempt") or 1)

    def result_path(self, rel):
        """The real path of a queue result inside <gpt_root>/<session>, or None."""
        if not rel:
            return None
        base = os.path.join(self.gpt_root or "", self.gpt_sess)
        p = rel if os.path.isabs(rel) else os.path.join(base, rel)
        return os.path.realpath(p) if inside(p, base, strict=True) else None

    def not_ours(self, item, author, att):
        """Why a queue item is not the one this review sent, or None: from, task, attempt and the
        result path reserved in the ledger must all match."""
        meta = item.get("meta") or {}
        want = {"from": "deliver", "task": author.id, "attempt": self.send_attempt(att)}
        for k, v in want.items():
            if meta.get(k) != v:
                return f"{k} {meta.get(k)!r}, want {v!r}"
        mine = self.result_path(att.get("result") or "")
        got = self.result_path(item.get("result") or "")
        if mine is None or got != mine:
            return f"result {item.get('result')!r}, want {att.get('result')!r}"
        return None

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
        text = (f"Review of {author.id} ({author.type}, risk {st.risk(author)}). One pass, then stop.\n"
                f"Read:\n{what}\n- Rules: {os.path.join(HERE, '..', 'docs', 'review-rules.md')}\n"
                f"Do:\n1. Write the result file named above. Its first three lines are exactly:\n"
                f"   verdict: pass|fix\n   open_high: <number>\n   target: {L.target_word(tgt)}\n"
                f"2. Then the findings, most severe first. Do not edit the reviewed files.\n")
        write_new(p, text)
        return p

    def ensure_waiter(self, rtid, author_id, qid):
        gd = os.path.join(self.cfg.run, "gpt")
        os.makedirs(gd, exist_ok=True)
        pidf, rcf, outf = (os.path.join(gd, f"{qid}.{x}") for x in ("pid", "rc", "out"))
        pid = None
        try:
            with open(pidf) as f:
                pid = int(f.read().strip() or 0)
        except (OSError, ValueError):
            pass
        if pid and pid_alive(pid, qid):
            return
        if os.path.exists(rcf):
            try:
                with open(rcf) as f:
                    rc = int(f.read().strip())
            except (OSError, ValueError):
                rc = None
            os.unlink(rcf)
            if rc in (3, 4):
                k = self.counter("gpt_wait", qid, 1)
                self.notes.append(f"{qid}: gpt_wait rc {rc} ({k}/3)")
                if k >= 3:
                    self.esc("gpt-wait", qid, author_id, False,
                             f"gpt_wait rc {rc} three times; the item is still in the queue")
                    return
        if f"esc:gpt-wait:{qid}" in self.load().keys:
            return
        waiter = os.path.join(self.gpt_tools or "", "gpt_wait.sh")
        script = 'w=$1; s=$2; q=$3; o=$4; r=$5; "$w" "$s" "$q" 240 >"$o" 2>&1; echo $? >"$r"'
        p = subprocess.Popen(["/bin/sh", "-c", script, "ws-gpt-wait", waiter, self.gpt_sess, qid,
                              outf, rcf], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True, env=self.gpt_env())
        with open(pidf, "w") as f:
            f.write(f"{p.pid}\n")
        self.notes.append(f"{qid}: waiting (pid {p.pid})")

    def gpt_done(self, rtid, qid, item):
        st = self.load()
        rt = st.task(rtid)
        att = [a for a in rt.attempts if a.get("queue_id") == qid][-1]
        path = self.result_path(att.get("result") or "")  # checked equal to the item's (not_ours)
        hdr = parse_header(path) if path else None
        want = L.target_word(rt.target)
        if hdr is None or hdr[2] != want:
            self.esc("result-header-unreadable", qid, rt.parent, False,
                     f"{path}: header {'unreadable' if hdr is None else 'target ' + hdr[2]} "
                     f"(want target {want})")
            return
        verdict, oh, _ = hdr

        def build(st):
            rt = st.task(rtid)
            if any(e.get("ev") == "result" and e.get("review") == rtid for e in st.lines):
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
        """GPT review cannot be had: normal risk -> a Claude review with cross false, high ->
        escalate and wait. Only when the id is in neither the queue nor the archive, or ended."""
        item = self.queue_item((self.load().task(rtid).attempt or {}).get("queue_id", ""))
        if item is not None and item["tag"] in ("queued", "running"):
            return

        def build(st):
            rt = st.task(rtid)
            author = st.task(rt.parent)
            lines = [L.ev("gpt-review-failed", f"{rtid}:gpt-failed", task=rtid, why=why)]
            if rt.state not in L.TERMINAL:
                lines.append(L.st_line(rtid, rt.state, "closed", why, f"{rtid}:gpt-failed:state"))
            acts = L.flow_actions(self.flow, {"on": "gpt-review-failed", "risk": st.risk(author)})
            for a in acts:
                if a["action"] == "review_claude":
                    req = {"id": rt.line.get("req") or rtid, "target": rt.target}
                    lines.append(L.ev("review-substitute", f"{rtid}:substitute", task=author.id,
                                      req=req["id"], **{"from": "gpt", "to": "claude"},
                                      why=f"gpt review {rtid} failed: {why}"))
                    n = len([x for x in st.tasks.values() if x.type == "review"
                             and x.plan == author.plan
                             and x.line.get("key") != f"{rtid}:fallback"]) + 1
                    lines += self.review_lines(st, author, req, a, n, 0, 0, key=f"{rtid}:fallback")
                else:
                    lines += L.b_escalate(st, "gpt-review-failed", rtid, task=author.id,
                                          cause=f"{why}; high risk waits for chief")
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
            return  # registered: the launch step starts it and ws inbox shows the events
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
        question asked with `ws request question` is its question line), close, msg-ack, or the
        StopFailure hook's stop line. Only lines written after the session's last wake-ack (or,
        before any wake, its attempt line) count: a stop line serves one wake, the next wake
        needs a new one. Otherwise the time of that line (or of the wake-ack or attempt) for
        the escalate. Other lines the hooks write for it (attempt, ack, wake-ack) and state
        lines are not its own."""
        start, since = 0, 0
        for i, o in enumerate(st.lines):
            if o.get("kind") == "event" and o.get("ev") == "wake-ack":
                r = st.reserves.get(o.get("rid")) or {}
                mine = sid in (o.get("sid"), (r.get("line") or {}).get("sid"))
            else:
                mine = o.get("kind") == "attempt" and o.get("sid") == sid
            if mine:
                start, since = i + 1, ts(o)
        own = []
        for o in st.lines[start:]:
            by = o.get("by") or {}
            if by.get("sid") != sid or (o.get("kind") == "event" and o.get("ev") == "state"):
                continue
            if by.get("who") in ("hook", "deliver") and o.get("ev") != "stop":
                continue
            own.append(o)
        if own:
            last = own[-1]
            if last.get("kind") == "question" or (
                    last.get("kind") == "event" and last.get("ev") in SELF_STOP_EVS + ("stop",)):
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
        text = (f"ws: wake {rid}, {len(eids)} events ({', '.join(eids)}). Run ws inbox, handle "
                f"each, then ws handled <eid>. No worktree.")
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
                      f"- Target word for the header: {L.target_word(tgt)}\n"
                      f"- Risk: {st.risk(t)}  Cross-vendor: {t.line.get('cross', True)}\n")
            text = (f"# Task {t.id}\n\n- Plan: {t.plan}  Role: review  Attempt: {n}\n"
                    f"- Review {t.parent}; the request is in ./in/REQUEST.md (read only).\n"
                    f"- Output: ./out/review.md, first three lines `verdict: pass|fix`, "
                    f"`open_high: <n>`, `target: {L.target_word(tgt)}`.\n"
                    f"- Then `ws result --verdict ... --open-high ... --file out/review.md`.\n\n"
                    "Run `ws inbox` first. Report only through `ws`. Write only under ./out.\n")
        else:
            text = (f"# Task {t.id}\n\n- Plan: {t.plan}  Role: {role}  Attempt: {n}\n"
                    f"- Goal: {p.get('goal')}\n- Done when: {'; '.join(p.get('done_when') or [])}\n"
                    f"- Paths you may change: {', '.join(p.get('paths') or [])}\n"
                    f"- Inputs: {', '.join(t.input or []) or '-'}\n- Output: {t.output or '-'}\n"
                    f"- Repo: {repo.get('url') or '-'} (base {repo.get('base') or '-'}); "
                    "clone into ./repo. No worktree.\n\nRun `ws inbox` first. Report only through `ws`.\n")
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
        if t.type == "review":
            prompt = (f"Task {tid}. Read ./TASK.md and ./in/REQUEST.md. Write only under ./out. "
                      "Do not create a worktree. Run ws inbox first.")
        else:
            prompt = (f"Task {tid}. Read ./TASK.md, then ./STATE.md if it exists. Work in this folder; "
                      "clone into ./repo. Do not create a worktree. Run ws inbox first.")
        args = ["--bg", "--agent", f"ws-{role}", "-n", name]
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
        self.commit(lambda st: lines)
        if r.rc not in (0, "timeout"):
            self.used.pop(rid, None)
            self.expire_launch(rid, "launch-failed")

    def launched_sid(self, name, folder, rid, out=""):
        """The full session id of the session just launched as `name` in `folder`: the one live
        list entry whose id no other attempt has (the SessionStart hook may already have attached
        it to this reservation) and, when `claude --bg` printed a short id, that starts with it.
        None when the list does not show exactly one (then ws inbox does not attach and the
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

    # ============================================================ 9. heartbeat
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
    for k in ("gpt_root", "gpt_tools"):
        v = cfg.get(k)
        if v is not None and (not isinstance(v, str) or not os.path.isabs(v)):
            return f"{k} must be an absolute path"
    if not isinstance(cfg.get("claude_bin", "claude"), str) or not cfg.get("claude_bin", "claude"):
        return "claude_bin must be a command name or path"
    gs = cfg.get("gpt_session", "gpt-rv")
    if not isinstance(gs, str) or not re.match(r"^[A-Za-z0-9_-]+$", gs):
        return "gpt_session must be a plain name"
    slots = cfg.get("slots", {})
    if not isinstance(slots, dict) or set(slots) - {"plans", "claude"} or not all(
            isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in slots.values()):
        return "slots must be {plans: int >= 0, claude: int >= 0}"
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
