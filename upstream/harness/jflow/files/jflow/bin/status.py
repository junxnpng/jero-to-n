#!/usr/bin/env python3
"""jflow status board (plan 4, last paragraph). Read only: writes nothing anywhere.

Usage: status.py [--json]

The first line is the age of the delivery heartbeat (DELIVER STALE <m>m when it is older than
five minutes). Then hook errors, the chief mailbox (unread items, the armed await), the usage-limit record, the limit stop, plans and their
tasks, the session list (with structure names the ledger does not know), the GPT reviews that
run or wait (one `codex exec` process each, found as the delivery script finds them), the
delivery lock, open questions and open escalations. Claude sessions read this instead of
`cat`-ing files under run/.
Exit 0; 2 without a config.
"""
import fcntl
import json
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import jflowledger as L  # noqa: E402

STALE = L.HEARTBEAT_STALE   # the same limit ends a jflow await (exit 6)
LIMIT_FRESH = 1800
ROLE_NAME = re.compile(r"^(chief|idea|plan|impl|review|eval|probe|web)(-|$)")


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def when(v):
    if isinstance(v, (int, float)):
        return v / 1000.0 if v > 1e11 else float(v)
    if isinstance(v, str):
        try:
            return when(float(v))
        except ValueError:
            return L.parse_t(v)
    return None


def age_txt(sec):
    if sec is None:
        return "?"
    sec = int(sec)
    return f"{sec // 60}m" if sec >= 60 else f"{sec}s"


def heartbeat(cfg, now):
    hb = read_json(os.path.join(cfg.run, "deliver.heartbeat"))
    if not isinstance(hb, dict):
        return {"line": "DELIVER NO HEARTBEAT", "stale": True, "age": None, "hb": None}
    t = when(hb.get("t"))
    age = None if t is None else now - t
    stale = age is None or age > STALE
    line = (f"DELIVER STALE {age_txt(age)}" if stale else f"deliver ok, heartbeat {age_txt(age)} ago")
    extra = []
    if hb.get("errors"):
        extra.append(f"errors {len(hb['errors'])}: {hb['errors'][-1]}")
    if hb.get("suspect"):
        extra.append(f"list not trusted {hb['suspect']} tick(s), missing "
                     f"{','.join(hb.get('missing') or [])}")
    if extra:
        line += " | " + " | ".join(extra)
    return {"line": line, "stale": stale, "age": age, "hb": hb}


def hook_errors(cfg):
    p = os.path.join(cfg.run, "hook-errors.log")
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            rows = [r.rstrip("\n") for r in f if r.strip()]
    except OSError:
        rows = []
    return {"count": len(rows), "last": rows[-1] if rows else None}


def limits(cfg, now):
    lim = read_json(os.path.join(cfg.run, "limits.json"))
    out = {"known": False}
    if isinstance(lim, dict):
        t = when(lim.get("t"))
        out.update(age=None if t is None else now - t, model=lim.get("model"))
        for k in ("five_hour", "seven_day"):
            out[k] = (lim.get(k) or {}).get("used_percentage")
        out["known"] = t is not None and now - t < LIMIT_FRESH
    ls = read_json(os.path.join(cfg.run, "limit-stop.json"))
    out["stop"] = ls if isinstance(ls, dict) else None
    return out


def sessions(cfg, st):
    try:
        r = subprocess.run([cfg.claude_bin, "agents", "--json", "--all"], capture_output=True,
                           text=True, timeout=15, stdin=subprocess.DEVNULL)
        data = json.loads(r.stdout) if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, ValueError):
        data = None
    if not isinstance(data, list):
        return None
    known = {}
    for t in st.tasks.values():
        for a in t.attempts:
            if a.get("sid"):
                known[a["sid"]] = (t.id, a.get("n"))
    roots = [os.path.realpath(r) for r in cfg.roots()]
    out = []
    for d in data:
        if not isinstance(d, dict):
            continue
        sid = d.get("sessionId")
        cwd = os.path.realpath(d.get("cwd") or "/")
        in_root = any(cwd == r or cwd.startswith(r + os.sep) for r in roots)
        if sid in known or (ROLE_NAME.match(d.get("name") or "") and in_root):
            tid, n = known.get(sid, (None, None))
            out.append({"sid": sid, "name": d.get("name"), "state": d.get("state"), "task": tid,
                        "attempt": n})
    return out


def _deliver():
    """bin/deliver.py as a module: status uses the reaper's own test of a live run."""
    from importlib import util
    spec = util.spec_from_file_location("jflow_deliver", os.path.join(HERE, "deliver.py"))
    mod = util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def gpt_runs(cfg, st):
    """One entry per GPT review that is open (its author not cancelled), and one per run that
    is still alive whatever its review's state; state waiting, running, stopping or ended."""
    D = _deliver()
    ctl_root = os.path.join(cfg.run, "gpt-run")
    lines = {}
    for o in st.lines:
        if o.get("kind") == "event" and o.get("ev") == "gpt-run":
            lines.setdefault(o.get("queue_id"), o)
    tracked = {q for q in lines if not os.path.lexists(os.path.join(ctl_root, q, "ended"))}
    alive = D.runs_alive(tracked) if tracked else {}
    runs = []
    for rt in st.tasks.values():
        if rt.type != "review" or rt.engine != "gpt":
            continue
        att = [a for a in rt.attempts if a.get("queue_id")]
        if not att:
            continue
        qid = att[-1]["queue_id"]
        author = st.tasks.get(rt.parent)
        closed = rt.state in L.TERMINAL or (author is not None and author.state == "cancelled")
        live = alive.get(qid) if qid in tracked else None
        if closed and not live:
            continue
        line = lines.get(qid)
        if line is None:
            state = "waiting"
        elif live:
            killed = os.path.lexists(os.path.join(ctl_root, qid, "killed"))
            state = "stopping" if closed or killed else "running"
        else:
            state = "ended"
        runs.append({"id": qid, "review": rt.id, "task": rt.parent, "model": rt.model,
                     "effort": rt.effort, "state": state,
                     "pid": min(p.pid for p in live) if live else None,
                     "since": (line or {}).get("t")})
    slots = (cfg.get("slots") or {}).get("gpt", 2)
    return {"slots": slots, "runs": runs}


def chief_mail(cfg, st):
    """Unread chief items and the armed await, live only while its lock is held (the probe
    opens the lock file read-only and only when it exists)."""
    rec = L.await_record(cfg)
    live = bool(rec) and L.flock_held(L.await_lock(cfg))
    return {"unread": len(L.chief_unread(st)),
            "await": {"pid": rec.get("pid"), "sid": rec.get("sid")} if live else None}


def lock_held(cfg):
    p = os.path.join(cfg.run, "deliver.lock")
    if not os.path.exists(p):
        return False
    try:
        fd = os.open(p, os.O_RDONLY)
    except OSError:
        return None
    try:
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        fcntl.flock(fd, fcntl.LOCK_UN)
        return False
    except OSError:
        return True
    finally:
        os.close(fd)


def collect(cfg):
    now = L.now_dt().timestamp()
    st = L.load(cfg)
    released = {e.get("task") for e in st.lines
                if e.get("ev") == "state" and e.get("from") == "blocked"}
    plans = []
    for pid, p in st.plans.items():
        pl = p["line"]
        tasks = []
        for tid in p["tasks"]:
            t = st.tasks[tid]
            cp = t.last("checkpoint")
            tasks.append({"task": tid, "state": "reviewed" if t.type == "plan" and t.state == "passed"
                          else t.state, "attempt": (t.attempt or {}).get("n"),
                          "checkpoint": L.target_word((cp or {}).get("target")),
                          "hold": bool(t.hold), "legacy": bool(t.legacy)})
        plans.append({"plan": pid, "status": p["status"], "risk": pl.get("risk"),
                      "deps": pl.get("deps") or [], "hold": bool(p.get("hold")),
                      "legacy": bool(pl.get("legacy")), "tasks": tasks})
    questions = []
    for qid, q in st.questions.items():
        if q["answer"] or q["expired"]:
            continue
        ql = q["line"]
        t = when(ql.get("t"))
        questions.append({"qid": qid, "to": ql.get("to"), "what": ql.get("what"),
                          "task": ql.get("task"), "waited": None if t is None else now - t,
                          "head": (ql.get("target") or {}).get("head")})
    escalates = []
    for e in st.escalates:
        tid = e.get("task")
        if tid and (tid in released or (st.tasks.get(tid) and st.tasks[tid].state in L.TERMINAL)):
            continue
        escalates.append({"t": e.get("t"), "reason": e.get("reason"), "ref": e.get("ref"),
                          "task": tid, "cause": e.get("cause")})
    try:
        size = os.path.getsize(cfg.ledger)
    except OSError:
        size = 0
    return {"heartbeat": heartbeat(cfg, now), "hook_errors": hook_errors(cfg),
            "chief_mail": chief_mail(cfg, st),
            "limits": limits(cfg, now), "plans": plans, "sessions": sessions(cfg, st),
            "gpt": gpt_runs(cfg, st), "deliver_lock": lock_held(cfg), "questions": questions,
            "escalates": escalates, "broken": len(st.broken), "ledger_bytes": size}


def render(s):
    out = [s["heartbeat"]["line"]]
    he = s["hook_errors"]
    out.append(f"hook errors: {he['count']}" + (f" (last: {he['last'][:160]})" if he["last"] else ""))
    cm = s["chief_mail"]
    out.append(f"chief mailbox: {cm['unread']} unread, "
               + (f"await armed (pid {cm['await']['pid']})" if cm["await"] else "no await"))
    lm = s["limits"]
    if lm["known"]:
        out.append(f"limits: 5h {lm.get('five_hour')}% 7d {lm.get('seven_day')}% "
                   f"({age_txt(lm.get('age'))} ago, {lm.get('model')})")
    else:
        out.append("limits: unknown"
                   + (f" (record {age_txt(lm.get('age'))} old)" if lm.get("age") else ""))
    if lm.get("stop"):
        out.append(f"limit stop: {json.dumps(lm['stop'], ensure_ascii=False)}")
    if s["broken"]:
        out.append(f"LEDGER BROKEN: {s['broken']} line(s); run jflow check")
    out.append(f"ledger: {s['ledger_bytes']} bytes"
               + ("  (over 10 MB)" if s["ledger_bytes"] > 10 << 20 else ""))
    out.append("plans:")
    for p in s["plans"]:
        flags = " ".join(x for x in ("hold" if p["hold"] else "", "legacy" if p["legacy"] else "") if x)
        out.append(f"  {p['plan']} [{p['status']}] risk={p['risk']}" + (f" {flags}" if flags else "")
                   + (f" deps={','.join(p['deps'])}" if p["deps"] else ""))
        for t in p["tasks"]:
            out.append(f"    {t['task']:<32} {t['state']:<16} attempt={t['attempt']} "
                       f"cp={t['checkpoint']}")
    if s["sessions"] is None:
        out.append("sessions: list unavailable")
    else:
        out.append(f"sessions: {len(s['sessions'])}")
        for d in s["sessions"]:
            out.append(f"  {d['name'] or '-':<28} {d['state'] or '-':<8} {d['sid']} "
                       + (f"{d['task']} #{d['attempt']}" if d["task"] else "NOT IN LEDGER"))
    g = s["gpt"]
    n = {k: sum(1 for r in g["runs"] if r["state"] == k) for k in ("running", "stopping", "waiting")}
    out.append(f"gpt reviews: {n['running']} running, {n['stopping']} stopping, "
               f"{n['waiting']} waiting (slots {g['slots']})")
    now = L.now_dt().timestamp()
    for r in g["runs"]:
        t = when(r["since"])
        age = f" {age_txt(now - t)}" if t is not None and r["state"] != "waiting" else ""
        out.append(f"  [{r['state']}{age}] {r['id']} {r['review']} {r['model']} {r['effort']}"
                   + (f" pid {r['pid']}" if r["pid"] else ""))
    out.append(f"deliver lock: {'held' if s['deliver_lock'] else 'free'}")
    for q in s["questions"]:
        out.append(f"question {q['qid']} -> {q['to']} {q['what']} {q['task']} "
                   f"waited {age_txt(q['waited'])}" + (f" head={q['head']}" if q["head"] else ""))
    for e in s["escalates"]:
        out.append(f"escalate {e['t']} {e['reason']} {e['ref']} task={e['task']}"
                   + (f": {e['cause']}" if e.get("cause") else ""))
    return "\n".join(out)


def main(argv):
    try:
        cfg = L.load_config()
    except L.ConfigMissing as e:
        print(str(e), file=sys.stderr)
        return 2
    s = collect(cfg)
    if "--json" in argv[1:]:
        s["heartbeat"].pop("hb", None)
        print(json.dumps(s, ensure_ascii=False, indent=1))
    else:
        print(render(s))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
