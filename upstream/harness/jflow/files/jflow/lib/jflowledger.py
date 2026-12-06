"""jflow ledger library: config, identity, the one write function, fold, transitions, can_pass,
path overlap, fingerprints, and the ledger-only steps of the flow.

Standard library only; runs on Python 3.8+. Every write goes through commit(): lock ->
fold -> build(state) -> per-line transition check -> one append -> fsync -> unlock. Each
line has a fixed `key` built from the line that caused it and an action name; a key that is
already in the ledger is not written again, so a build that died between lines can be run
again and only fills in what is missing.

Exit codes used by the callers: 0 done, 2 usage or no config, 3 refused by a check,
4 this identity may not do it, 5 a fingerprint or SHA is stale. `jflow await` adds 6 (delivery
heartbeat stale), 7 (hook errors grew) and 8 (replaced or signalled).

The chief mailbox is derived by the fold: every escalate line, every question line with
`to: chief` and every close line with `notify: chief` is a chief item, unread until its
`chief-handled` line exists. No writer files an item, so none can forget to.
"""
import fcntl
import fnmatch
import hashlib
import json
import os
import re
import secrets
import subprocess
import time
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
V = 1

STATES = ("registered", "reserved", "active", "waiting", "review-requested", "in-review", "fix",
          "passed", "go-asked", "go-given", "pr-open", "closed", "blocked", "stopped-limit",
          "cancelled")
TERMINAL = ("closed", "cancelled")
TASK_TYPES = ("design", "plan", "impl", "review", "judge", "eval", "probe", "web")
ROLES = ("chief", "idea", "plan", "impl", "review", "eval", "probe", "web")
RISKS = ("normal", "high")
WHO = ("chief", "operator", "session", "hook", "deliver")
OPS = ("chief", "operator")
ALL = WHO
# States a session identity may never write (exit 4).
TOOL_ONLY = ("passed", "go-asked", "reserved", "in-review")

# (from, to) -> who may write it. "*" as from means any non-terminal state.
TRANSITIONS = {
    ("registered", "reserved"): ("deliver",) + OPS,
    ("reserved", "registered"): ("deliver",) + OPS,
    ("reserved", "active"): ("hook", "session", "deliver") + OPS,
    ("active", "waiting"): ALL,
    ("waiting", "active"): ALL,
    ("pr-open", "waiting"): ALL,
    ("active", "review-requested"): ("session", "deliver") + OPS,
    ("review-requested", "in-review"): ("deliver",),
    ("in-review", "fix"): ("deliver",),
    ("in-review", "passed"): ("deliver",),
    ("in-review", "review-requested"): ("deliver",),
    ("fix", "active"): ("session", "hook", "deliver") + OPS,
    ("passed", "go-asked"): ("deliver",),
    ("go-asked", "go-given"): OPS,
    ("go-asked", "review-requested"): ("session", "deliver") + OPS,
    ("go-given", "review-requested"): ("session", "deliver") + OPS,
    ("go-given", "pr-open"): ("session",),
    ("active", "stopped-limit"): ("hook",),
    ("stopped-limit", "active"): ALL,
    ("*", "blocked"): ALL,
    ("*", "closed"): ("deliver",) + OPS,
    ("*", "cancelled"): OPS,
    ("*", "registered"): OPS,  # jflow relaunch
}
# Sessions may close their own task from these states (jflow done, jflow result for a review).
SESSION_CLOSE_FROM = ("active", "waiting", "pr-open")


class JflowError(Exception):
    code = 3

    def __init__(self, msg, code=None):
        super().__init__(msg)
        if code is not None:
            self.code = code


class ConfigMissing(JflowError):
    code = 2


class Reject(JflowError):
    code = 3


class Forbidden(JflowError):
    code = 4


class Stale(JflowError):
    code = 5


# ---------------------------------------------------------------- time and ids

def now_dt():
    """Current time in KST; JFLOW_NOW (ISO 8601 or epoch seconds) overrides it for tests."""
    fake = os.environ.get("JFLOW_NOW")
    if fake:
        try:
            return datetime.fromtimestamp(float(fake), KST)
        except ValueError:
            return datetime.fromisoformat(fake).astimezone(KST)
    return datetime.now(KST)


def now_iso():
    return now_dt().isoformat(timespec="seconds")


def parse_t(s):
    try:
        return datetime.fromisoformat(s).timestamp()
    except (TypeError, ValueError):
        return None


def new_id(prefix):
    return f"{prefix}{datetime.now(KST):%Y%m%d%H%M%S}{secrets.token_hex(3)}"


# ---------------------------------------------------------------- config

PATH_KEYS = ("data_root", "work_root", "board_path", "claude_bin", "codex_bin", "gpt_root")


def _expand(p):
    return os.path.expanduser(os.path.expandvars(p)) if isinstance(p, str) else p


def config_path(env=None):
    env = os.environ if env is None else env
    return env.get("JFLOW_CONFIG") or os.path.join(env.get("HOME", os.path.expanduser("~")),
                                                ".config/jflow/config.json")


class Config:
    """The parsed config file. Missing file, bad JSON or no data_root -> ConfigMissing."""

    def __init__(self, data, path):
        self.path = path
        self.data = data
        for k in PATH_KEYS:
            if k in data:
                data[k] = _expand(data[k])
        data["rehearsal_roots"] = [_expand(p) for p in data.get("rehearsal_roots", [])]
        for r in data.get("roles", {}).values():
            if "cwd" in r:
                r["cwd"] = _expand(r["cwd"])
            r["write"] = [_expand(p) for p in r.get("write", [])]
        if not data.get("data_root"):
            raise ConfigMissing(f"jflow: config {path} has no data_root")
        self.enabled = bool(data.get("enabled"))
        self.data_root = data["data_root"]
        self.ledger = os.path.join(self.data_root, "ledger.jsonl")
        self.lock = os.path.join(self.data_root, "ledger.lock")
        self.run = os.path.join(self.data_root, "run")
        self.sessions = os.path.join(self.run, "sessions")
        self.work_root = data.get("work_root")
        self.rehearsal_roots = data["rehearsal_roots"]
        self.operators = [str(x) for x in data.get("operators", [])]
        self.board_path = data.get("board_path")
        self.claude_bin = data.get("claude_bin") or "claude"
        self.roles = data.get("roles", {})

    def get(self, k, default=None):
        return self.data.get(k, default)

    def roots(self):
        return [r for r in [self.work_root] + self.rehearsal_roots if r]


def load_config(env=None):
    path = config_path(env)
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise ConfigMissing(f"jflow: no config ({path})")
    except (OSError, ValueError) as e:
        raise ConfigMissing(f"jflow: config {path} unreadable: {e}")
    if not isinstance(data, dict):
        raise ConfigMissing(f"jflow: config {path} is not an object")
    return Config(data, path)


# ---------------------------------------------------------------- markers and identity

SID_RE = re.compile(r"^[A-Za-z0-9_.-]{1,128}$")


def marker_path(cfg, sid):
    if not sid or not SID_RE.match(sid):
        return None
    return os.path.join(cfg.sessions, f"{sid}.json")


def read_marker(cfg, sid):
    p = marker_path(cfg, sid)
    if not p:
        return None
    try:
        with open(p, encoding="utf-8") as f:
            m = json.load(f)
        return m if isinstance(m, dict) else None
    except (OSError, ValueError):
        return None


def write_marker(cfg, sid, marker):
    """Write run/sessions/<sid>.json atomically. Fields: role, task, plan, n, name, cwd (+extra)."""
    p = marker_path(cfg, sid)
    if not p:
        raise Reject(f"bad session id {sid!r}")
    os.makedirs(cfg.sessions, exist_ok=True)
    tmp = f"{p}.tmp{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(marker, f, ensure_ascii=False, sort_keys=True)
        f.write("\n")
    os.replace(tmp, p)
    return p


class Identity:
    """who: chief | operator | session (role from the marker) | readonly (a session with no
    marker that is not an operator: read commands only)."""

    def __init__(self, who, sid=None, marker=None, why=""):
        self.who = who
        self.sid = sid
        self.marker = marker or {}
        self.why = why
        self.role = self.marker.get("role") or ("chief" if who in OPS else None)
        self.task = self.marker.get("task")
        self.plan = self.marker.get("plan")
        self.n = self.marker.get("n")

    @property
    def is_op(self):
        return self.who in OPS

    @property
    def readonly(self):
        return self.who == "readonly"

    def by(self):
        return {"who": self.who, "role": self.role, "sid": self.sid}

    def as_dict(self):
        return {"who": self.who, "role": self.role, "sid": self.sid, "task": self.task,
                "plan": self.plan, "n": self.n, "why": self.why}


def identify(cfg, env=None):
    """2-6: marker -> its role; operators -> operator; no session variable -> operator;
    otherwise read-only. The working folder never gives an identity."""
    env = os.environ if env is None else env
    sid = env.get("CLAUDE_CODE_SESSION_ID") or None
    if sid is None:
        return Identity("operator", None, why="no CLAUDE_CODE_SESSION_ID (a person or cron)")
    m = read_marker(cfg, sid)
    if m:
        if m.get("role") == "chief":
            return Identity("chief", sid, m, why="marker role chief")
        return Identity("session", sid, m, why="marker")
    if sid in cfg.operators:
        return Identity("operator", sid, why="listed in operators")
    return Identity("readonly", sid, why="session without a marker and not an operator")


def by_tool(who, sid=None, role=None):
    """`by` for lines written by the hooks (who=hook) or the delivery script (who=deliver)."""
    assert who in WHO
    return {"who": who, "role": role, "sid": sid}


# ---------------------------------------------------------------- lines

def mk(_kind, _key, **fields):
    """A ledger line without v/id/t/by; commit() fills those."""
    d = {"kind": _kind, "key": _key}
    d.update(fields)
    return d


def ev(_ev, _key, **fields):
    return mk("event", _key, ev=_ev, **fields)


def st_line(task, frm, to, why, key, legacy=False):
    d = ev("state", key, task=task, **{"from": frm, "to": to, "why": why})
    if legacy:
        d["legacy"] = True
    return d


# ---------------------------------------------------------------- fold

class TaskView:
    def __init__(self, line):
        self.line = line
        self.id = line["task"]
        self.state = "registered"
        self.prev = None
        self.attempts = []
        self.events = []
        self.hold = bool(line.get("hold"))   # cleared by a release event
        self.relaunched = False              # a relaunch after the last attempt

    def __getattr__(self, k):  # line fields (type, role, plan, risk, ...)
        if k.startswith("__"):
            raise AttributeError(k)
        return self.line.get(k)

    def evs(self, name):
        return [e for e in self.events if e.get("ev") == name]

    def last(self, name):
        e = self.evs(name)
        return e[-1] if e else None

    @property
    def attempt(self):
        return self.attempts[-1] if self.attempts else None


class State:
    def __init__(self):
        self.lines = []
        self.broken = []      # [(lineno, raw)]
        self.keys = set()
        self.plans = {}       # id -> {"line", "status", "tasks"}
        self.tasks = {}       # id -> TaskView
        self.questions = {}   # qid -> {"line", "answer", "expired"}
        self.reserves = {}    # rid -> {"line", "launch", "ack", "wake_ack", "expire"}
        self.effects = {}     # fid -> {"begin", "done", "resolve"}
        self.msgs = {}        # eid -> {"line", "ack", "done", "drop", "delivers"}
        self.escalates = []
        self.anomalies = []   # [(lineno, text)]
        self.dup_qids = set()  # qids written twice: no answer is taken for them
        self.max_q = 0        # highest Q<n> ever written (questions are never renumbered)
        self.chief_items = {}  # item id -> {"id", "line", "kind", "handled"}, in ledger order

    def task(self, tid):
        t = self.tasks.get(tid)
        if t is None:
            raise Reject(f"no task {tid}")
        return t

    def plan_of(self, t):
        return (self.plans.get(t.plan) or {}).get("line", {})

    def risk(self, t):
        return t.risk or self.plan_of(t).get("risk") or "normal"

    def open_reserves(self, for_=None):
        out = []
        for rid, r in self.reserves.items():
            if r["expire"]:
                continue
            f = r["line"].get("for", "launch")
            if f == "launch" and r["ack"]:
                continue
            if f == "wake" and r["wake_ack"]:
                continue
            if for_ and f != for_:
                continue
            out.append(r)
        return out


QID_RE = re.compile(r"^Q([0-9]+)$")
KINDS = ("plan", "task", "attempt", "question", "answer", "question-expired", "event")
# Fields a line must carry (besides kind), by kind and by event name.
NEED = {"plan": ("plan",), "task": ("task", "plan"), "attempt": ("task", "n"),
        "question": ("qid", "task"), "answer": ("qid",), "question-expired": ("qid",),
        "event": ("ev",)}
NEED_EV = {"state": ("task", "from", "to"), "reserve": ("rid",), "launch": ("rid",),
           "ack": ("rid",), "wake-ack": ("rid",), "reserve-expire": ("rid",),
           "effect-begin": ("fid", "task"), "effect-done": ("fid",), "effect-resolve": ("fid",),
           "msg": ("eid", "task"), "msg-ack": ("eid",), "msg-done": ("eid",),
           "msg-drop": ("eid",), "deliver": ("eids",), "result": ("review", "task"),
           "request": ("task",), "checkpoint": ("task", "cid"), "relaunch": ("task",),
           "review-substitute": ("task", "req"), "gpt-run": ("task", "queue_id"),
           "review-absent": ("task", "req", "engine"),
           "review-decision": ("task", "req", "decision"), "chief-handled": ("item",)}


def validate_line(o):
    """None if the line can be folded, else why not. jflow check, commit and the delivery script
    all use this through fold(), so a bad line is reported with its number instead of raising."""
    if not isinstance(o, dict):
        return "not an object"
    kind = o.get("kind")
    if not isinstance(kind, str) or kind not in KINDS:
        return f"unknown kind {kind!r}"
    if kind == "event" and not isinstance(o.get("ev"), str):
        return f"event name {o.get('ev')!r} is not a string"
    if not isinstance(o.get("key", ""), str):
        return "key is not a string"
    need = NEED[kind] + (NEED_EV.get(o.get("ev"), ()) if kind == "event" else ())
    for k in need:
        v = o.get(k)
        if v is None or v == "":
            return f"{kind}{'/' + str(o.get('ev')) if kind == 'event' else ''} without {k}"
        if k == "eids":
            if not isinstance(v, list):
                return "deliver eids is not a list"
        elif k == "n":
            if not isinstance(v, int) or isinstance(v, bool):
                return "attempt n is not an integer"
        elif not isinstance(v, str):
            return f"{k} is not a string"
    if kind == "event" and o.get("ev") == "result":
        oh = o.get("open_high")
        if not isinstance(oh, int) or isinstance(oh, bool) or oh < 0:
            return f"result open_high {oh!r} is not an integer >= 0"
    return None


def next_qid(st):
    """Highest Q<n> ever written + 1; a qid is never reused (expired and legacy ones count)."""
    return f"Q{st.max_q + 1}"


def _chief_item(st, o, kind):
    """File line `o` as a chief mailbox item. Its id is the line's ledger id (the key for a
    line without one); a line seen twice keeps its first entry."""
    iid = o.get("id") or o.get("key")
    if iid and iid not in st.chief_items:
        st.chief_items[iid] = {"id": iid, "line": o, "kind": kind, "handled": None}


def _apply(st, o, lineno=0):
    kind = o.get("kind")
    tid = o.get("task")
    if o.get("key"):
        st.keys.add(o["key"])
    if kind == "plan":
        st.plans[o["plan"]] = {"line": o, "status": "open", "tasks": [], "hold": bool(o.get("hold"))}
    elif kind == "task":
        st.tasks[tid] = TaskView(o)
        if o.get("plan") in st.plans:
            st.plans[o["plan"]]["tasks"].append(tid)
    elif kind == "attempt":
        if tid in st.tasks:
            st.tasks[tid].attempts.append(o)
            st.tasks[tid].relaunched = False
        else:
            st.anomalies.append((lineno, f"attempt for unknown task {tid}"))
    elif kind == "question":
        qid = o["qid"]
        m = QID_RE.match(qid)
        if m:
            st.max_q = max(st.max_q, int(m.group(1)))
        if o.get("to") == "chief":
            _chief_item(st, o, "question")
        if qid in st.questions:
            st.dup_qids.add(qid)
            st.anomalies.append((lineno, f"question id {qid} written twice; reconcile by hand"))
            return st.lines.append(o)
        st.questions[qid] = {"line": o, "answer": None, "expired": None}
    elif kind == "answer":
        q = st.questions.get(o.get("qid"))
        if q is not None:
            q["answer"] = o
    elif kind == "question-expired":
        q = st.questions.get(o.get("qid"))
        if q is not None:
            q["expired"] = o
    elif kind == "event":
        e = o.get("ev")
        t = st.tasks.get(tid) if tid else None
        if t is not None:
            t.events.append(o)
        if e == "state" and t is not None:
            if o.get("to") == "blocked" and t.state != "blocked":
                t.prev = t.state
            t.state = o.get("to")
        elif e == "reserve":
            st.reserves[o["rid"]] = {"line": o, "launch": None, "ack": None, "wake_ack": None,
                                     "expire": None}
        elif e in ("launch", "ack", "wake-ack", "reserve-expire"):
            r = st.reserves.get(o.get("rid"))
            if r is not None:
                r[{"launch": "launch", "ack": "ack", "wake-ack": "wake_ack",
                   "reserve-expire": "expire"}[e]] = o
        elif e in ("effect-begin", "effect-done", "effect-resolve"):
            f = st.effects.setdefault(o.get("fid"), {"begin": None, "done": None, "resolve": None})
            f[e.split("-")[1]] = o
        elif e == "msg":
            st.msgs[o["eid"]] = {"line": o, "ack": None, "done": None, "drop": None, "delivers": []}
        elif e in ("msg-ack", "msg-done", "msg-drop"):
            m = st.msgs.get(o.get("eid"))
            if m is not None:
                m[e.split("-")[1]] = o
        elif e == "deliver":
            for eid in o.get("eids", []):
                if eid in st.msgs:
                    st.msgs[eid]["delivers"].append(o)
        elif e == "escalate":
            st.escalates.append(o)
            _chief_item(st, o, "close-note" if o.get("reason") == "close-note" else "escalate")
        elif e == "close" and o.get("plan") in st.plans and not tid:
            st.plans[o["plan"]]["status"] = o.get("status", "closed")
        elif e == "close" and o.get("notify") == "chief":
            _chief_item(st, o, "task-done")
        elif e == "chief-handled":
            it = st.chief_items.get(o.get("item"))
            if it is not None and it["handled"] is None:
                it["handled"] = o
        elif e == "relaunch" and t is not None:
            t.relaunched = True
        elif e == "release":
            if t is not None:
                t.hold = False
            elif o.get("plan") in st.plans:   # a plan release covers its tasks
                p = st.plans[o["plan"]]
                p["hold"] = False
                for x in p["tasks"]:
                    st.tasks[x].hold = False
    st.lines.append(o)


def read_ledger(path):
    """[(lineno, obj or None, raw)]; a missing file is an empty ledger."""
    out = []
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for i, raw in enumerate(f, 1):
                s = raw.rstrip("\n")
                if not s.strip():
                    continue
                try:
                    o = json.loads(s)
                except ValueError:
                    o = None
                if o is not None and validate_line(o) is not None:
                    o = None
                out.append((i, o, s))
    except FileNotFoundError:
        pass
    return out


def fold(rows):
    st = State()
    for lineno, o, raw in rows:
        if o is None:
            st.broken.append((lineno, raw[:200]))
            continue
        try:
            _apply(st, o, lineno)
        except (KeyError, TypeError, AttributeError, ValueError) as e:
            st.broken.append((lineno, f"cannot fold ({e!r}): {raw[:160]}"))
    return st


def line_problem(raw):
    """Why a raw ledger line is broken (for jflow check)."""
    try:
        o = json.loads(raw)
    except ValueError:
        return "not JSON"
    return validate_line(o) or "cannot fold"


def load(cfg):
    return fold(read_ledger(cfg.ledger))


# ---------------------------------------------------------------- transitions

def check_transition(st, line, by):
    """Raise Reject (exit 3) for a transition the table does not have, Forbidden (exit 4) for
    one this writer may not make. Legacy state lines (import-legacy) are not checked."""
    if line.get("kind") != "event" or line.get("ev") != "state" or line.get("legacy"):
        return
    t = st.task(line["task"])
    frm, to = t.state, line.get("to")
    who = by.get("who")
    if line.get("from") != frm:
        raise Reject(f"{t.id}: state is {frm}, not {line.get('from')}")
    if to not in STATES:
        raise Reject(f"{t.id}: unknown state {to}")
    if who == "session" and to in TOOL_ONLY:
        raise Forbidden(f"{t.id}: a session may not set {to}")
    if frm in TERMINAL:
        raise Reject(f"{t.id}: {frm} is final")
    if frm == "blocked" and to == t.prev:
        allowed = OPS
    elif to == "closed" and who == "session" and frm in SESSION_CLOSE_FROM:
        allowed = ("session",)
    else:
        allowed = TRANSITIONS.get((frm, to)) or TRANSITIONS.get(("*", to))
    if allowed is None or frm == to:
        raise Reject(f"{t.id}: no transition {frm} -> {to}")
    if who not in allowed:
        raise Forbidden(f"{t.id}: {who} may not move {frm} -> {to}")


def check_current(st, ident):
    """A session may write only as its task's current attempt: the marker's session id and
    attempt number equal the last attempt line, and no relaunch came after it. Checked inside
    the lock by every session write command. Returns (task, n); Forbidden (exit 4) otherwise."""
    t = st.tasks.get(ident.task or "")
    if t is None:
        raise Forbidden(f"jflow: no task {ident.task} for this marker")
    a = t.attempt
    if not a or a.get("sid") != ident.sid or str(a.get("n")) != str(ident.n):
        raise Forbidden(f"jflow: this session (attempt {ident.n}) is not {t.id}'s current attempt "
                        f"({(a or {}).get('n')}); stop here")
    if t.relaunched:
        raise Forbidden(f"jflow: {t.id} was relaunched after attempt {a.get('n')}; stop here")
    if t.state in TERMINAL:
        raise Reject(f"jflow: {t.id} is {t.state}; nothing more to write")
    # A manual task (chief or idea started by hand and registered by SessionStart with
    # manual and hold, so the delivery script never launches a copy) still reads and handles
    # its events; jflow effect begin refuses any task on hold, manual or not.
    if t.hold and not t.manual:
        raise Reject(f"jflow: {t.id} is on hold; wait for chief's jflow release")
    return t, int(a["n"])


def attach_refusal(st, t):
    """Why a new session may not attach to a launch reservation of task `t`, or None. The
    same ends as check_current: a closed or cancelled task, a closed plan, a task or plan on
    hold (a manual task on hold is the exception). A launch can outlive its task when the
    cancel lands while the session starts."""
    if t.state in TERMINAL:
        return f"{t.id} is {t.state}"
    p = st.plans.get(t.plan) or {}
    if p.get("status") in TERMINAL:
        return f"plan {t.plan} is {p.get('status')}"
    if (t.hold or p.get("hold")) and not t.manual:
        return f"{t.id} is on hold"
    return None


# States in which a session may begin an external effect (pr-create: go-given only).
EFFECT_STATES = ("active", "go-given", "pr-open")


# ---------------------------------------------------------------- commit

class Out:
    """What a build returns: lines to write, and an exit code/message for the caller (a build
    may write an escalate and still refuse, e.g. exit 3)."""

    def __init__(self, lines=None, rc=0, msg="", data=None):
        self.lines = list(lines or [])
        self.rc = rc
        self.msg = msg
        self.data = data
        self.written = []
        self.state = None


def _lock(path, wait):
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    deadline = time.monotonic() + wait
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fd
        except OSError:
            if time.monotonic() >= deadline:
                os.close(fd)
                raise JflowError(f"ledger busy (lock not taken in {wait}s)", 3)
            time.sleep(0.02)


_test_crash_after = None  # tests: write only the first N new lines, then raise


def commit(cfg, build, by, wait=10.0, allow_broken=False):
    """The only way to write the ledger. build(state) returns an Out or a list of lines.
    Lines whose key is already in the ledger (or earlier in the batch) are dropped; the rest
    are checked line by line against the transition table on a running copy of the state,
    then appended with one write and fsync'd. Raises JflowError subclasses; nothing is written
    then."""
    os.makedirs(cfg.data_root, exist_ok=True)
    fd = _lock(cfg.lock, wait)
    try:
        st = load(cfg)
        if st.broken and not allow_broken:
            raise Reject(f"ledger has {len(st.broken)} broken line(s) (first at line "
                         f"{st.broken[0][0]}); run jflow check")
        out = build(st)
        if not isinstance(out, Out):
            out = Out(out)
        new = []
        for ln in out.lines:
            if not ln.get("key"):
                raise JflowError(f"internal: line without key {ln}", 3)
            if ln["key"] in st.keys:
                continue
            full = {"v": V, "id": new_id("L"), "key": ln["key"], "t": now_iso(),
                    "kind": ln["kind"], "by": ln.get("by") or by}
            full.update({k: v for k, v in ln.items() if k not in full})
            bad = validate_line(full)
            if bad:
                raise JflowError(f"internal: refusing to write a bad line ({bad}): {ln}", 3)
            check_transition(st, full, full["by"])
            _apply(st, full)
            new.append(full)
        if new:
            crash = _test_crash_after if _test_crash_after is not None else (
                int(os.environ["JFLOW_TEST_CRASH_AFTER"]) if os.environ.get("JFLOW_TEST_CRASH_AFTER") else None)
            todo = new if crash is None else new[:crash]
            data = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in todo)
            with open(cfg.ledger, "ab") as f:
                if f.tell() > 0:
                    with open(cfg.ledger, "rb") as r:
                        r.seek(-1, os.SEEK_END)
                        if r.read(1) != b"\n":
                            data = "\n" + data
                f.write(data.encode("utf-8"))
                f.flush()
                os.fsync(f.fileno())
            if crash is not None and crash < len(new):
                raise RuntimeError(f"test crash after {crash} line(s)")
        out.written = new
        out.state = st
        return out
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


# ---------------------------------------------------------------- fingerprints and targets

def doc_fp(path):
    """sha256 of the file, first 16 hex; None if it cannot be read."""
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:16]
    except OSError:
        return None


def git_rev(repo, rev, timeout=3):
    if not repo or not os.path.isdir(repo):
        return None
    try:
        r = subprocess.run(["git", "-C", repo, "rev-parse", "--verify", "-q", f"{rev}^{{commit}}"],
                           capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None


def git_head(repo, timeout=3):
    return git_rev(repo, "HEAD", timeout)


def git_base(repo, base, timeout=3):
    """The SHA the base ref names now: origin/<base> if the clone has it, else <base>."""
    base = base or "main"
    return git_rev(repo, f"origin/{base}", timeout) or git_rev(repo, base, timeout)


def task_dir(cfg, st, t):
    """The task's working folder: the cwd of its last attempt, else <root>/<role>/<plan>/."""
    for a in reversed(t.attempts):
        if a.get("cwd"):
            return a["cwd"]
    root = st.plan_of(t).get("work_root") or cfg.work_root or ""
    if t.type == "review":
        return os.path.join(root, "review", t.id)
    return os.path.join(root, t.role or t.type or "", t.plan or "")


def is_doc(target):
    return isinstance(target, dict) and "doc" in target


def current_target(cfg, st, t):
    """Recompute a task's target now: {doc, fp} for a document, {repo, base, base_sha, head}
    for code. A review task's target is its parent's."""
    if t.type == "review" and t.parent and t.parent in st.tasks:
        return current_target(cfg, st, st.tasks[t.parent])
    tgt = dict(t.target or {})
    d = task_dir(cfg, st, t)
    if is_doc(tgt):
        tgt["fp"] = doc_fp(os.path.join(d, tgt["doc"]))
    else:
        clone = os.path.join(d, "repo")
        tgt["head"] = git_head(clone)
        tgt["base_sha"] = git_base(clone, tgt.get("base"))
    return tgt


def same_target(a, b):
    """Documents: same file and fingerprint. Code: same repo, base SHA and head SHA."""
    if not isinstance(a, dict) or not isinstance(b, dict):
        return False
    if is_doc(a) or is_doc(b):
        return a.get("doc") == b.get("doc") and a.get("fp") is not None and a.get("fp") == b.get("fp")
    return (a.get("head") is not None and a.get("base_sha") is not None
            and a.get("repo") == b.get("repo") and a.get("base_sha") == b.get("base_sha")
            and a.get("head") == b.get("head"))


def target_word(tgt):
    """The one word the review result header carries: the doc fingerprint or the head SHA."""
    return (tgt or {}).get("fp") if is_doc(tgt) else (tgt or {}).get("head")


# ---------------------------------------------------------------- paths: overlap

def _split_path(p):
    k, sep, rest = p.partition(":")
    return (k, rest) if sep else ("", p)


def _fixed_prefix(glob):
    m = re.search(r"[*?\[]", glob)
    return glob[:m.start()] if m else glob


def paths_overlap(a, b):
    """'repo:glob' entries. Same repo key and one fixed prefix starts with the other, or
    fnmatch matches either way."""
    ka, ga = _split_path(a)
    kb, gb = _split_path(b)
    if ka != kb:
        return False
    pa, pb = _fixed_prefix(ga), _fixed_prefix(gb)
    if pa.startswith(pb) or pb.startswith(pa):
        return True
    return fnmatch.fnmatch(ga, gb) or fnmatch.fnmatch(gb, ga)


def overlaps(st, paths, skip_plan=None):
    """[(plan id, mine, theirs)] against every plan that is not closed or cancelled
    (hold and legacy plans count)."""
    out = []
    for pid, p in st.plans.items():
        if pid == skip_plan or p["status"] in TERMINAL:
            continue
        for a in paths:
            for b in p["line"].get("paths") or []:
                if paths_overlap(a, b):
                    out.append((pid, a, b))
    return out


def dep_cycle(st, pid, deps):
    graph = {k: list(v["line"].get("deps") or []) for k, v in st.plans.items()}
    graph[pid] = list(deps)
    seen, stack = set(), [(pid, iter(graph[pid]))]
    path = {pid}
    while stack:
        node, it = stack[-1]
        nxt = next(it, None)
        if nxt is None:
            stack.pop()
            path.discard(node)
            continue
        if nxt in path:
            return True
        if nxt in seen:
            continue
        seen.add(nxt)
        path.add(nxt)
        stack.append((nxt, iter(graph.get(nxt, []))))
    return False


# ---------------------------------------------------------------- reviews: can_pass

# The reviews a request needs, by risk; written on the request line as `need`.
NEED_REVIEWS = {"normal": ["gpt"], "high": ["gpt", "claude"]}


class Verdict:
    """can_pass's answer. `wait`: a review this request runs has no result yet (nothing is
    decided, no line is written). `disagree`: the results differ on blocking and chief has
    not decided. `note` goes on the passed line."""

    def __init__(self, ok, code, why, results=None, need_question=None, wait=False,
                 disagree=False, note=""):
        self.ok, self.code, self.why = ok, code, why
        self.results = results or []
        self.need_question = need_question
        self.wait, self.disagree, self.note = wait, disagree, note

    def __repr__(self):
        return f"Verdict(ok={self.ok}, code={self.code}, why={self.why!r})"


def review_requests(t):
    return [e for e in t.evs("request") if e.get("what") == "review"]


def last_request(t):
    reqs = review_requests(t)
    return reqs[-1] if reqs else None


def request_by_id(t, rid):
    for e in review_requests(t):
        if e.get("id") == rid:
            return e
    return None


def need_for(st, t):
    return list(NEED_REVIEWS.get(st.risk(t), NEED_REVIEWS["normal"]))


def absent_of(t, req):
    """The review-absent lines of this request: a reviewer that does not run (a failed GPT
    review on a high-risk request, or chief's `jflow review absent`), one per engine."""
    out = {}
    for e in t.evs("review-absent"):
        if e.get("req") == (req or {}).get("id"):
            out.setdefault(e.get("engine"), e)
    return list(out.values())


def review_is_absent(st, rt):
    """True when the engine of review task `rt` is recorded absent for the request it
    reviews: its result is not written (checked in the result transaction)."""
    t = st.tasks.get(rt.parent or "")
    req = request_by_id(t, rt.req) if t is not None else None
    return bool(req) and (rt.engine or "claude") in {e.get("engine") for e in absent_of(t, req)}


def rounds_rows_only(text):
    """The table rows of a ROUNDS.md (the lines that start with `|`), or None without one.
    Only rows are stored and given to reviewers, so no other text of the file reaches them;
    the rows themselves are not checked."""
    rows = [ln.strip() for ln in (text or "").splitlines() if ln.strip().startswith("|")]
    return "\n".join(rows) + "\n" if rows else None


def absent_note(t, req):
    """' (gpt absent: limit)' for the record on a passed line or a fix message; '' when every
    needed reviewer ran."""
    a = absent_of(t, req)
    return " (" + "; ".join(f"{e.get('engine')} absent: {e.get('why')}" for e in a) + ")" if a else ""


def need_of(st, t, req):
    """The reviews this request needs: its `need` list, with each review-substitute event of
    the same request (written by the delivery script, e.g. GPT failed on a normal task)
    replacing one `from` engine by `to`, then without each engine recorded absent."""
    need = list(req.get("need") or need_for(st, t))
    for s in t.evs("review-substitute"):
        if s.get("req") == req.get("id") and s.get("from") in need:
            need[need.index(s["from"])] = s.get("to")
    for a in absent_of(t, req):
        if a.get("engine") in need:
            need.remove(a["engine"])
    return need


def review_tasks(st, t, req_id):
    """Review tasks of this author task made for request `req_id`."""
    return [r for r in st.tasks.values()
            if r.type == "review" and r.parent == t.id and req_id and r.req == req_id]


def results_for(st, rt):
    """Result lines of review task rt for the same request."""
    return [e for e in st.lines if e.get("kind") == "event" and e.get("ev") == "result"
            and e.get("review") == rt.id and e.get("req") == rt.req]


def _result_valid(st, author, rt, res):
    """Condition 1: the review task was written by the delivery script and the result comes
    from that review's own session (Claude) or from the delivery script with the queue id (GPT)."""
    if (rt.line.get("by") or {}).get("who") != "deliver":
        return False, "review task not made by the delivery script"
    by = res.get("by") or {}
    if rt.engine == "gpt":
        qids = [a.get("queue_id") for a in rt.attempts if a.get("queue_id")]
        if by.get("who") != "deliver" or not qids or res.get("queue_id") != qids[-1]:
            return False, "gpt result not from the delivery script with the queue id"
        return True, ""
    rsids = {a.get("sid") for a in rt.attempts if a.get("sid")}
    asids = {a.get("sid") for a in author.attempts if a.get("sid")}
    if not by.get("sid") or by.get("sid") not in rsids:
        return False, "result not written by the review session"
    if by.get("sid") in asids:
        return False, "result written by the author"
    return True, ""


def request_results(st, t, req):
    """[(review task, result)]: the valid results of this request on its own target. A result
    of an engine recorded absent (it arrived after the review-absent line) does not count."""
    results = []
    gone = {e.get("engine") for e in absent_of(t, req)}
    for rt in review_tasks(st, t, req.get("id")):
        if not same_target(rt.target, req.get("target")) or (rt.engine or "claude") in gone:
            continue
        res = results_for(st, rt)
        if not res or not same_target(res[-1].get("target"), req.get("target")):
            continue
        ok, _why = _result_valid(st, t, rt, res[-1])
        if ok:
            results.append((rt, res[-1]))
    return results


def blocks(res):
    """A result blocks when its verdict is not pass or it counts an open High."""
    return res.get("verdict") != "pass" or res.get("open_high") != 0


def missing_engine(need, results):
    """The first engine of `need` that has no valid result, or None."""
    have = [(rt.engine or "claude") for rt, _ in results]
    for e in need:
        if e not in have:
            return e
        have.remove(e)
    return None


def decision_of(t, req):
    """Chief's `jflow review decide` line for this request, or None."""
    d = [e for e in t.evs("review-decision") if e.get("req") == (req or {}).get("id")]
    return d[-1] if d else None


def no_cross_answer(st, t, req):
    """The user's no-cross question for this very request, if any (expired or duplicate ids
    never count)."""
    for qid, q in st.questions.items():
        ln = q["line"]
        if (ln.get("task") == t.id and ln.get("what") == "no-cross" and ln.get("req") == req.get("id")
                and not q["expired"] and qid not in st.dup_qids):
            return q
    return None


def _open_high_ok(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def _pass_checks(st, t, req, results, note=""):
    """What a pass still needs once no result blocks (or chief decided pass): on a
    high-risk task without a cross-vendor result (a result marked `cross: false`, or GPT
    recorded absent), the user's yes to the no-cross question of this request."""
    note = absent_note(t, req) + note
    cross_false = (any(r.get("cross") is False or rt.line.get("cross") is False for rt, r in results)
                   or any(a.get("engine") == "gpt" for a in absent_of(t, req)))
    if st.risk(t) == "high" and cross_false:
        q = no_cross_answer(st, t, req)
        if ((q or {}).get("answer") or {}).get("value") != "yes":
            return Verdict(False, 3, "no-cross", results, need_question="no-cross")
        return Verdict(True, 0, "pass (no-cross approved)", results, note=note)
    return Verdict(True, 0, "pass", results, note=note)


def can_pass(cfg, st, task_id, now_target=None):
    """2-3, bound to the current request; one decision per request. Order: valid results of
    this request on its target -> the target is still current -> every needed review has a
    result (else `wait`) -> open_high is well formed -> blocking or not: every result blocks
    -> fix; none -> the pass checks; mixed -> chief's decision, fix or pass (none yet:
    `disagree`).
    Verdict.code: 0 pass, 3 refused, 5 stale target."""
    t = st.task(task_id)
    req = last_request(t)
    if req is None:
        return Verdict(False, 3, "no review request")
    results = request_results(st, t, req)
    if not results:
        return Verdict(False, 3, "no valid review result")
    now = now_target if now_target is not None else current_target(cfg, st, t)
    if not same_target(req.get("target"), now):
        return Verdict(False, 5, "stale target", results)
    missing = missing_engine(need_of(st, t, req), results)
    if missing is not None:
        return Verdict(False, 3, f"waiting for a {missing} review", results, wait=True)
    if not all(_open_high_ok(r.get("open_high")) for _, r in results):
        return Verdict(False, 3, "open_high is not an integer >= 0", results)
    nblock = len([r for _, r in results if blocks(r)])
    if nblock == len(results):
        return Verdict(False, 3, "fix", results)
    if nblock == 0:
        return _pass_checks(st, t, req, results)
    dec = decision_of(t, req)
    how = (dec or {}).get("decision")
    if how == "fix":
        return Verdict(False, 3, "fix", results)
    if how == "pass":
        return _pass_checks(st, t, req, results, f" (chief: finding deferred: {dec.get('why')})")
    return Verdict(False, 3, "disagree", results, disagree=True)


def approved_go(st, t):
    """The PR GO question of the task's current request if it is answered go, not expired and
    its id is not duplicated; else None. Only the last PR GO question counts."""
    req = last_request(t) or {}
    for qid, q in reversed(list(st.questions.items())):
        ql = q["line"]
        if ql.get("task") != t.id or ql.get("what") != "pr-go":
            continue
        if ql.get("req") != req.get("id") or q["expired"] or qid in st.dup_qids:
            return None
        a = q["answer"]
        return q if a and a.get("value") == "go" else None
    return None


# ---------------------------------------------------------------- shared builders

def b_escalate(st, reason, ref, task=None, block=False, cause=""):
    """One escalate per (reason, ref); with block, the task goes to blocked (once)."""
    key = f"esc:{reason}:{ref}"
    lines = [ev("escalate", key, reason=reason, ref=ref, task=task, cause=cause)]
    if block and task and task in st.tasks:
        t = st.tasks[task]
        if t.state not in TERMINAL + ("blocked",):
            lines.append(st_line(task, t.state, "blocked", reason, f"{key}:blocked"))
    return lines


# Stop lines the Stop hook accepts as a session's last own line (wait, request, close from
# jflow done; a question line does not count: it leaves the task active). msg-ack is not one: reading the inbox and stopping
# leaves the session unwakeable. deliver.SELF_STOP_EVS is its own, wider set.
HOOK_STOP_EVS = ("wait", "request", "close")
# A chief `jflow event add` event of these kinds waits while its task is in review.
REVIEW_HOLD = ("review-requested", "in-review")
EVENT_ADD_EVS = ("wake",)


def in_review_hold(t):
    """The task is in review for the hold: review-requested or in-review, or blocked while in
    one of them (`jflow release` returns it there, so the same review goes on)."""
    return t.state in REVIEW_HOLD or (t.state == "blocked" and t.prev in REVIEW_HOLD)


def own_lines(st, sid):
    """The session's own ledger lines since its last wake-ack (or, before any wake, its attempt
    line): lines with by.sid == sid, not state lines, not hook/deliver lines except `stop`.
    Returns (lines, since, start_id): since is the time of that start line (0.0 when none)
    and start_id its id (None when none)."""
    start, since, start_id = 0, 0.0, None
    for i, o in enumerate(st.lines):
        if o.get("kind") == "event" and o.get("ev") == "wake-ack":
            r = st.reserves.get(o.get("rid")) or {}
            mine = sid in (o.get("sid"), (r.get("line") or {}).get("sid"))
        else:
            mine = o.get("kind") == "attempt" and o.get("sid") == sid
        if mine:
            start, since, start_id = i + 1, parse_t(o.get("t")) or 0.0, o.get("id")
    own = []
    for o in st.lines[start:]:
        by = o.get("by") or {}
        if by.get("sid") != sid or (o.get("kind") == "event" and o.get("ev") == "state"):
            continue
        if by.get("who") in ("hook", "deliver") and o.get("ev") != "stop":
            continue
        own.append(o)
    return own, since, start_id


def is_stop_line(o, evs, questions=True):
    """An event whose ev is in evs, or (with questions) a question line. The Stop hook passes
    questions=False: a question leaves the task active, so it is no stop line there."""
    return bool(o) and ((questions and o.get("kind") == "question")
                        or (o.get("kind") == "event" and o.get("ev") in evs))


def b_msg(to_task, role, text, key, file=None, target=None, **more):
    eid = new_id("E")
    return ev("msg", key, task=to_task, to={"task": to_task, "role": role}, eid=eid, text=text,
              file=file, target=target, **more)


def unresolved_effects(st, task_id, before_n=None):
    out = []
    for fid, f in st.effects.items():
        b = f["begin"]
        if not b or b.get("task") != task_id or f["done"] or f["resolve"]:
            continue
        if before_n is None or (b.get("n") or 0) < before_n:
            out.append(fid)
    return out


def open_effect(st, task_id, what, ref):
    """The fid of an open (not done, not resolved) effect with this task, kind and ref."""
    for fid, f in st.effects.items():
        b = f["begin"]
        if (b and b.get("task") == task_id and b.get("what") == what and b.get("ref") == ref
                and not f["done"] and not f["resolve"]):
            return fid
    return None


def b_rerequest(st, t, now, frm, base_key, why):
    """A review request for the new target `now` (request line first, then the state line, so
    a crash between them is finished by the next run), carrying the last request's
    previous-round table as it is; with no checkpoint at `now`, escalate and block instead."""
    w = target_word(now)
    cps = [c for c in t.evs("checkpoint") if same_target(c.get("target"), now)]
    if not cps or not w:
        return b_escalate(st, "target-changed-no-checkpoint", f"{t.id}:{w}", task=t.id, block=True,
                          cause=why)
    k = f"{base_key}:{w}:rereq"
    return [ev("request", k, task=t.id, what="review", target=now, packet=None, rejected_high=0,
               rebuttal=None, cid=cps[-1]["cid"], need=need_for(st, t), why=why,
               rounds=(last_request(t) or {}).get("rounds")),
            st_line(t.id, frm, "review-requested", why, f"{k}:state")]


def _finish_rerequest(st, t):
    """A tool-made request whose state line is missing (the run died between the two)."""
    req = last_request(t)
    if (t.state in ("in-review", "go-asked", "go-given") and req and req.get("key", "").endswith(":rereq")
            and f"{req['key']}:state" not in st.keys):
        return [st_line(t.id, t.state, "review-requested", req.get("why") or "re-request",
                        f"{req['key']}:state")]
    return []


def msg_stale(tg, now):
    """A message pinned to a target that is no longer current: another fingerprint, or another
    head or (when it names one) base SHA."""
    tg = tg or {}
    if tg.get("fp"):
        return tg["fp"] != (now or {}).get("fp")
    if tg.get("head"):
        return (tg["head"] != (now or {}).get("head")
                or bool(tg.get("base_sha") and tg["base_sha"] != (now or {}).get("base_sha")))
    return False


def go_target(q):
    """What a PR GO question approves: {repo, base, base_sha, head}."""
    return dict((q or {}).get("line", {}).get("target") or {})


def head_changed_lines(cfg, st, t, now=None):
    """2-2 'target changes': for a go-asked/go-given task whose repo, base SHA or HEAD is no
    longer the one the PR GO question names, expire the question, drop stale messages, and
    either ask for a review of the new target (when it has a checkpoint) or escalate.
    `now` is the current target (computed when None; a head string is taken as HEAD).
    Resumable: an already expired question still yields the lines that are missing."""
    if t.state not in ("go-asked", "go-given"):
        return []
    if not isinstance(now, dict):
        head = now
        now = current_target(cfg, st, t)
        if head is not None:
            now["head"] = head
    fin = _finish_rerequest(st, t)
    if fin:
        return fin
    qs = [q for qid, q in st.questions.items() if q["line"].get("task") == t.id
          and q["line"].get("what") == "pr-go" and qid not in st.dup_qids]
    if not qs:
        return []
    q = qs[-1]
    qt = go_target(q)
    if same_target(qt, now):
        return []
    lines = []
    qid = q["line"]["qid"]
    lines.append(mk("question-expired", f"{qid}:expired", qid=qid, task=t.id,
                    why=f"target changed: head {str(qt.get('head'))[:12]} -> {str(now.get('head'))[:12]}, "
                        f"base {str(qt.get('base_sha'))[:12]} -> {str(now.get('base_sha'))[:12]}"))
    for eid, m in st.msgs.items():
        ml = m["line"]
        if ml.get("task") == t.id and not m["done"] and not m["drop"] and msg_stale(ml.get("target"), now):
            lines.append(ev("msg-drop", f"{eid}:drop", task=t.id, eid=eid, why="stale"))
    lines += b_rerequest(st, t, now, t.state, f"{qid}", "target changed after review")
    return lines


FIX_TEXT = "review asks for fixes"


def fix_msg(st, t, req, text):
    """The one message of a fix decision: every result file of the request, blocking ones
    first, then passing ones. None when the request has no valid result."""
    results = request_results(st, t, req)
    if not results:
        return None
    rs = [r for _, r in results if blocks(r)] + [r for _, r in results if not blocks(r)]
    files = [r["file"] for r in rs if r.get("file")]
    return b_msg(t.id, t.role, text, f"{req['id']}:fix:msg", file=files[0] if files else None,
                 target=req.get("target"), files=files, req=req["id"])


def _fix_lines(st, t, req, text):
    m = fix_msg(st, t, req, text)
    return [st_line(t.id, "in-review", "fix", text, f"{req['id']}:fix")] + ([m] if m else [])


def fix_msg_missing(st, t):
    """A task in fix whose request has no fix message yet: neither the request-keyed one nor
    one a version before the per-request decision wrote (keyed by a result line)."""
    req = last_request(t)
    if t.state != "fix" or req is None or f"{req['id']}:fix:msg" in st.keys:
        return False
    return not any(f"{r['id']}:fix:msg" in st.keys
                   for rt in review_tasks(st, t, req["id"]) for r in results_for(st, rt))


def deferred_files(st, t, req):
    """The blocking result files a pass by chief's decision left open."""
    if not req or decision_of(t, req) is None:
        return []
    return [r["file"] for _, r in request_results(st, t, req) if blocks(r) and r.get("file")]


def b_on_result(cfg, st, task_id, now_target=None):
    """The flow after review results (pass_check / ask_user), resumable at every line. From
    in-review, once every review the request runs has a result, it writes one decision:
    fix (+ one message with every result file) / passed / the no-cross question / one
    review-disagree escalate (results differ on blocking; chief decides); a changed target
    gets a new request as before. From fix it fills a missing message; from passed it writes
    the PR GO question (impl) or registers the impl task (plan)."""
    t = st.task(task_id)
    lines = []
    fin = _finish_rerequest(st, t)
    if fin:
        return Out(fin)
    req = last_request(t)
    rkey = (req or {}).get("id", "none")
    state = t.state
    if state == "in-review":
        v = can_pass(cfg, st, task_id, now_target)
        if v.ok:
            lines.append(st_line(t.id, "in-review", "passed", f"reviews passed{v.note}",
                                 f"{rkey}:passed"))
            state = "passed"
        elif v.code == 5:
            now = now_target or current_target(cfg, st, t)
            lines += b_rerequest(st, t, now, "in-review", rkey, "target changed")
        elif v.wait:
            pass
        elif v.why == "fix":
            lines += _fix_lines(st, t, req, FIX_TEXT + absent_note(t, req))
        elif v.disagree:
            cause = "; ".join(f"{r.get('file')} ({rt.engine or 'claude'}: verdict {r.get('verdict')}, "
                              f"open_high {r.get('open_high')})" for rt, r in v.results)
            lines += b_escalate(st, "review-disagree", rkey, task=t.id, block=False,
                                cause=f"results differ on blocking: {cause}. Decide with "
                                      f"jflow review decide {t.id} --as fix | --as pass --why W")
        elif v.need_question == "no-cross":
            lines.append(mk("question", f"{rkey}:ask:no-cross", qid=next_qid(st), to="user", task=t.id,
                            what="no-cross", options=["yes", "no"], default="no",
                            target=req.get("target"), req=rkey))
        if not v.ok:
            return Out(lines, data=v)
    if state == "fix":
        if fix_msg_missing(st, t):
            why = next((e.get("why") for e in t.evs("state") if e.get("key") == f"{rkey}:fix"), None)
            m = fix_msg(st, t, req, why or FIX_TEXT)
            if m:
                lines.append(m)
        return Out(lines)
    if state == "passed":
        if t.type == "impl":
            tgt = (req or {}).get("target") or {}
            lines.append(mk("question", f"{rkey}:ask:pr-go", qid=next_qid(st), to="user", task=t.id,
                            what="pr-go", options=["go", "hold"], default="hold",
                            target={"repo": tgt.get("repo"), "base": tgt.get("base"),
                                    "base_sha": tgt.get("base_sha"), "head": tgt.get("head")},
                            req=rkey))
            lines.append(st_line(t.id, "passed", "go-asked", "ask the user for PR GO",
                                 f"{rkey}:go-asked"))
        elif t.type == "plan":
            iid = f"{t.plan}.impl"
            if iid not in st.tasks:
                p = st.plan_of(t)
                repo = p.get("repo") or {}
                lines.append(mk("task", f"{t.plan}:impl:create", task=iid, plan=t.plan, type="impl",
                                role="impl", risk=st.risk(t), target={"repo": repo.get("url"),
                                                                       "base": repo.get("base")},
                                input=[f"{t.id}:{target_word((req or {}).get('target'))}"]
                                + [f"deferred:{f}" for f in deferred_files(st, t, req)],
                                output=None, parent=None, engine="claude",
                                model=p.get("plan_model"), effort=None, hold=False, legacy=False))
    return Out(lines)


def tick_ledger(cfg, by=None):
    """The ledger-only part of a delivery tick: answers become wake messages (after the head is
    checked again), go-asked/go-given tasks whose HEAD moved are expired, stale messages are
    dropped. Returns the lines written. The delivery script (bundle C) calls this every tick."""
    by = by or by_tool("deliver")
    heads = {}

    def build(st):
        lines = []
        for t in st.tasks.values():
            if t.hold or t.legacy or t.state not in ("go-asked", "go-given"):
                continue
            if t.id not in heads:
                heads[t.id] = current_target(cfg, st, t)
            now = dict(heads[t.id])
            moved = head_changed_lines(cfg, st, t, now)
            if moved:
                lines += moved
                continue
            q = approved_go(st, t) if t.state == "go-given" else None
            if q:
                ql = q["line"]
                qt = go_target(q)
                lines.append(b_msg(t.id, t.role, f"open the PR for {qt.get('head')}", f"{ql['qid']}:wake",
                                   target={"repo": qt.get("repo"), "base_sha": qt.get("base_sha"),
                                           "head": qt.get("head")}))
        return lines

    return commit(cfg, build, by, wait=20).written


# ---------------------------------------------------------------- chief mailbox

# Task types whose `jflow done` files a task-done item for chief.
CHIEF_DONE_TYPES = ("probe", "eval", "web")
ITEM_TEXT_MAX = 300   # the free text of an item (a cause, an expiry reason); ids and paths are never cut


def chief_unread(st):
    """The unread chief items in ledger order: every item without a chief-handled line.
    Nothing else makes an item read (an answered or expired question stays until handled)."""
    return [it for it in st.chief_items.values() if it["handled"] is None]


def _cut(text):
    s = " ".join(str(text or "").split())
    return s if len(s) <= ITEM_TEXT_MAX else s[:ITEM_TEXT_MAX] + "..."


def chief_item_text(st, item):
    """One line for an item. Only the free text is cut; the item id, the question id, the
    task id, the file and the output path are printed whole."""
    o = item["line"]
    head = f"{item['id']} {o.get('t')}"
    kind = item["kind"]
    if kind == "close-note":
        return f"{head} close-note task={o.get('task')}: {_cut(o.get('cause'))}"
    if kind == "escalate":
        return (f"{head} escalate {o.get('reason')} ref={o.get('ref')} task={o.get('task')}: "
                f"{_cut(o.get('cause'))}")
    if kind == "question":
        s = (f"{head} question {o.get('qid')} from {o.get('task')} file={o.get('file')} "
             f"options={','.join(str(x) for x in o.get('options') or []) or '-'}")
        q = st.questions.get(o.get("qid")) or {}
        if q.get("line") is o and q.get("answer"):
            s += f" (answered: {q['answer'].get('value')})"
        elif q.get("line") is o and q.get("expired"):
            s += f" (expired: {_cut(q['expired'].get('why'))})"
        return s
    return f"{head} done {o.get('task')} ({o.get('type')}): output {o.get('output')}"


def b_chief_handled(st, item_id, note=None, through=False):
    """chief-handled lines: for this item, or (through) for every unread item up to and
    including it in ledger order, so an item that arrived later stays unread. Reject when the
    id is no item; an item already handled yields no line."""
    if item_id not in st.chief_items:
        raise Reject(f"jflow: no chief item {item_id}")
    todo = []
    for iid, it in st.chief_items.items():
        if (through or iid == item_id) and it["handled"] is None:
            todo.append(it)
        if iid == item_id:
            break
    return [ev("chief-handled", f"{it['id']}:chief-handled", item=it["id"], note=note,
               about=it["line"].get("task")) for it in todo]


# ---------------------------------------------------------------- jflow await: run files

HEARTBEAT_STALE = 300   # seconds; jflow status and jflow await use the same limit
HOOK_ERROR_TAIL = 20    # lines of new hook errors an await prints


def when_ts(v):
    """Epoch seconds from a number (seconds or milliseconds), a numeric string or ISO 8601."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return v / 1000.0 if v > 1e11 else float(v)
    if isinstance(v, str):
        try:
            return when_ts(float(v))
        except ValueError:
            return parse_t(v)
    return None


def _read_obj(path):
    try:
        with open(path, encoding="utf-8") as f:
            o = json.load(f)
    except (OSError, ValueError):
        return None
    return o if isinstance(o, dict) else None


def _write_obj(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)


def heartbeat_state(cfg, now):
    """(stale, age, key) of run/deliver.heartbeat. A missing or unreadable file, or one
    without a time, is stale with age None; key is the heartbeat's `t` as a string, "none"
    without a file."""
    hb = _read_obj(os.path.join(cfg.run, "deliver.heartbeat"))
    if hb is None:
        return True, None, "none"
    t = when_ts(hb.get("t"))
    age = None if t is None else now - t
    return age is None or age > HEARTBEAT_STALE, age, str(hb.get("t"))


def await_file(cfg):
    return os.path.join(cfg.run, "chief-await.json")


def await_lock(cfg):
    return os.path.join(cfg.run, "chief-await.lock")


def await_handoff(cfg):
    return os.path.join(cfg.run, "chief-await.handoff.lock")


def await_seen(cfg):
    return os.path.join(cfg.run, "chief-await-seen.json")


def await_record(cfg):
    """run/chief-await.json as an object ({pid, sid, t, token}), or None."""
    return _read_obj(await_file(cfg))


def flock_held(path):
    """True when another process holds an exclusive flock on `path`. Read only: the file is
    opened read-only and only when it exists; the probe lock is released at once."""
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return False
    try:
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        fcntl.flock(fd, fcntl.LOCK_UN)
        return False
    except OSError:
        return True
    finally:
        os.close(fd)


def await_state(cfg, sid):
    """("live", pid): chief-await.json names this session and chief-await.lock is held, so a
    killed await (its file stays, its lock is gone) is not live and no pid is trusted.
    ("pending", pid): an await of this session holds the handoff lock: it has started and has
    not published its record yet (it may be replacing an older one right now).
    ("none", None) otherwise."""
    if not sid:
        return "none", None
    rec = await_record(cfg)
    if rec and rec.get("sid") == sid and flock_held(await_lock(cfg)):
        return "live", rec.get("pid")
    if flock_held(await_handoff(cfg)):
        ho = _read_obj(await_handoff(cfg))
        if ho and ho.get("sid") == sid:
            return "pending", ho.get("pid")
        rec = await_record(cfg)   # the handoff may have ended between the two probes
        if rec and rec.get("sid") == sid and flock_held(await_lock(cfg)):
            return "live", rec.get("pid")
    return "none", None


def await_live(cfg, sid):
    """An await of this session is live or about to be (see await_state)."""
    return await_state(cfg, sid)[0] != "none"


def _hook_log_stat(cfg):
    try:
        s = os.stat(os.path.join(cfg.run, "hook-errors.log"))
    except OSError:
        return {"hook_errors": 0, "ino": None}
    return {"hook_errors": s.st_size, "ino": s.st_ino}


def await_begin(cfg, write=True):
    """The hook-error baseline of an await: what run/chief-await-seen.json says was already
    reported ({"hook_errors": size, "ino": inode of the log}); with no such file, the log as
    it is now, stored at once (write=False, an observer that is not chief: not stored). Call
    it first of all, before any fold, so a line appended meanwhile is not taken for old."""
    seen = _read_obj(await_seen(cfg))
    n = (seen or {}).get("hook_errors")
    if isinstance(n, int) and not isinstance(n, bool) and n >= 0:
        return {"hook_errors": n, "ino": seen.get("ino")}
    base = _hook_log_stat(cfg)
    if write:
        _write_obj(await_seen(cfg), base)
    return base


def hook_error_news(cfg, base):
    """(text or None, new baseline). The log is another file than the baseline's (another
    inode: rotated or made again) or shorter than the reported size: everything in it is new
    and it is read from byte zero. Otherwise the bytes after the reported size are new."""
    now = _hook_log_stat(cfg)
    if now == base:
        return None, base
    start = base.get("hook_errors") or 0
    if (base.get("ino") is not None and now["ino"] != base["ino"]) or now["hook_errors"] < start:
        start = 0
    if now["hook_errors"] <= start:
        return None, now
    try:
        with open(os.path.join(cfg.run, "hook-errors.log"), "rb") as f:
            f.seek(start)
            data = f.read(now["hook_errors"] - start)
    except OSError:
        return None, base
    rows = [r for r in data.decode("utf-8", "replace").splitlines() if r.strip()]
    if not rows:
        return None, now
    more = len(rows) - HOOK_ERROR_TAIL
    text = "\n".join(([f"({more} earlier line(s) not shown)"] if more > 0 else [])
                     + rows[-HOOK_ERROR_TAIL:])
    return text, now


def await_alert(cfg, base, now):
    """(code, text, new baseline): 7 with the new hook-error lines, else 6 when the delivery
    heartbeat is stale, else None. The caller stores a changed baseline."""
    text, new = hook_error_news(cfg, base)
    if text is not None:
        return 7, text, new
    stale, age, _key = heartbeat_state(cfg, now)
    if stale:
        return 6, ("no heartbeat file" if age is None else f"{int(age)}s"), new
    return None, None, new


# ---------------------------------------------------------------- flow table

FLOW_ACTIONS = ("launch", "review_gpt", "review_claude", "review_absent", "wake", "pass_check",
                "ask_user", "judge", "escalate", "close_note")


def load_flow(path=None):
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "flow.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def flow_validate(flow):
    """Problems in the table: unknown action words, rules without on/do."""
    probs = []
    for i, r in enumerate(flow.get("rules", [])):
        if set(r) - {"on", "do", "note"} or "on" not in r or "do" not in r:
            probs.append(f"rule {i}: needs exactly on and do")
            continue
        for a in r["do"]:
            name = a if isinstance(a, str) else a.get("action")
            if name not in FLOW_ACTIONS:
                probs.append(f"rule {i}: unknown action {name}")
    return probs


def _match(on, ctx):
    for k, v in on.items():
        have = ctx.get(k)
        if isinstance(v, list):
            if have not in v:
                return False
        elif have != v:
            return False
    return True


def flow_actions(flow, ctx):
    """Actions for an event. ctx: {"on": event name, "type", "risk", "verdict", "engine",
    "what", "value", "hold", "legacy", ...}. hold/legacy tasks get nothing (an event for a
    legacy GPT task gets escalate only); an event the table does not have gets escalate."""
    if ctx.get("hold") or ctx.get("legacy"):
        if ctx.get("legacy") and ctx.get("engine") == "gpt":
            return [{"action": "escalate", "reason": "event for a legacy gpt task"}]
        return []
    for r in flow.get("rules", []):
        if _match(r["on"], ctx):
            return [a if isinstance(a, dict) else {"action": a} for a in r["do"]]
    return [{"action": "escalate", "reason": f"event not in the flow table: {ctx.get('on')}"}]
