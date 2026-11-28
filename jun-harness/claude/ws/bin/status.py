#!/usr/bin/env python3
"""ws status board (plan 4, last paragraph). Read only: writes nothing anywhere.

Usage: status.py [--json]

The first line is the age of the delivery heartbeat (DELIVER STALE <m>m when it is older than
five minutes). Then hook errors, the usage-limit record, the limit stop, plans and their
tasks, the session list (with structure names the ledger does not know), the GPT queue, the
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
import wsledger as L  # noqa: E402

STALE = 300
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


def gpt_queue(cfg):
    root, sess = cfg.get("gpt_root"), cfg.get("gpt_session", "gpt-rv")
    out = {"items": [], "window": read_json(os.path.join(cfg.run, f"{sess}.model"))}
    if not root:
        return out
    try:
        with open(os.path.join(root, sess, "queue.md"), encoding="utf-8", errors="replace") as f:
            for ln in f:
                m = re.match(r"^## (T-\S+) \[(queued|running|blocked)", ln)
                if m:
                    out["items"].append({"id": m.group(1), "tag": m.group(2)})
    except OSError:
        out["error"] = "queue unreadable"
    return out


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
            "limits": limits(cfg, now), "plans": plans, "sessions": sessions(cfg, st),
            "gpt": gpt_queue(cfg), "deliver_lock": lock_held(cfg), "questions": questions,
            "escalates": escalates, "broken": len(st.broken), "ledger_bytes": size}


def render(s):
    out = [s["heartbeat"]["line"]]
    he = s["hook_errors"]
    out.append(f"hook errors: {he['count']}" + (f" (last: {he['last'][:160]})" if he["last"] else ""))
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
        out.append(f"LEDGER BROKEN: {s['broken']} line(s); run ws check")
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
            out.append(f"  {d['name']:<28} {d['state']:<8} {d['sid']} "
                       + (f"{d['task']} #{d['attempt']}" if d["task"] else "NOT IN LEDGER"))
    g = s["gpt"]
    w = g.get("window") or {}
    out.append(f"gpt window: {w.get('model', '?')} {w.get('effort', '?')}"
               + (f" (set {w.get('t')})" if w.get("t") else " (no record)"))
    for it in g["items"]:
        out.append(f"  [{it['tag']}] {it['id']}")
    if g.get("error"):
        out.append(f"  {g['error']}")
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
