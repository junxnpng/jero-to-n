#!/usr/bin/env python3
"""SessionStart hook of the jflow structure (plan 3-1).

A session is a structure session only when all three hold: agent_type is `jflow-<role>`, the
cwd is under `<root>/<role>/<x>/` of work_root or a rehearsal root (chief: any folder, or
only roles.chief.cwd when the config has that key), and the session title starts with
`<role>-` (chief: `chief`). Anything else exits 0 at once, prints nothing and writes nothing.

For a structure session it attaches to exactly one open launch reservation of the same name
whose `launch` line (written by the delivery script) has the same rid, task, try and name,
this work folder as cwd and exactly this full session id (attempt, ack, reserved -> active;
the same keys as `jflow inbox`). It writes the marker run/sessions/<sid>.json only after the
attempt line is in the ledger, and prints three lines: the task, the path of `jflow`, and "run
jflow inbox first". Right after the three conditions and the session id check, before the ledger lock, it writes
a pending marker run/pending/<sid>.json (role, name, folder; no task); a successful attach
writes the marker and removes it, so a session that is not attached (lock busy, no launch
line yet, stray) keeps it and the guard refuses its external effects. When a reservation of
this name has no launch line yet (or two launch lines name this session), it writes no
ledger line and tells the session to run `jflow inbox` (which attaches once the launch is
recorded; the marker it writes then takes over).
On a resume of a session that already has the current attempt it fills, in the same commit,
what that attempt lacks (its reservation's ack, reserved -> active) and a wake-ack for an open
wake reservation of that session id. A second session id under a live name, a launch line
for another session id or folder, or a role session without a reservation gets one `stray`
line and no marker. chief and idea without a reservation register themselves (`manual:
true, hold: true`; the delivery script never launches a hold task).
A chief session is started by the user, so it is told what happened: an attached chief gets
the unread count of its mailbox, a line with the `jflow await` command (saying whether an
await of this session is armed), and a last line that points at the Startup steps of its role
card; a stray chief gets one line with the reason (it has no marker and must not do chief
work). Other roles get the three lines only.
"""
import json
import os
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
try:
    import jflow_hooklib as H  # noqa: E402
except Exception:  # noqa: BLE001 - fail open: without the helper nothing is the structure
    H = None

ROLES = ("chief", "idea", "plan", "impl", "review", "eval", "probe", "web")
SELF_REGISTER = ("chief", "idea")


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def structure_folder(c, role, cwd):
    """The work folder for this role and cwd, or None when the cwd is outside the structure."""
    rc = H.real(cwd)
    if not rc:
        return None
    if role == "chief":
        want = ((c.get("roles") or {}).get("chief") or {}).get("cwd")
        if not want:
            return rc  # no fixed chief folder: the folder the user started it in
        chief = H.real(want)
        return rc if chief and rc == chief else None
    roots = [c.get("work_root")] + list(c.get("rehearsal_roots") or [])
    for root in roots:
        rr = H.real(root)
        if not rr:
            continue
        base = os.path.join(rr, role)
        if H.under(rc, base) and rc != base:
            first = os.path.relpath(rc, base).split(os.sep)[0]
            return os.path.join(base, first)
    return None


def classify(data, c):
    """(role, folder, name) for a structure session, else None."""
    at = data.get("agent_type")
    if not isinstance(at, str) or not at.startswith("jflow-") or at[len("jflow-"):] not in ROLES:
        return None
    role = at[len("jflow-"):]
    name = data.get("session_title") or data.get("session_name") or ""
    if not isinstance(name, str):
        return None
    if role == "chief":
        if name != "chief" and not name.startswith("chief-"):
            return None
    elif not name.startswith(role + "-"):
        return None
    folder = structure_folder(c, role, data.get("cwd"))
    if not folder:
        return None
    return role, folder, name


def main():
    g = H.gate(need_marker=False)
    if g is None:
        return 0
    data, c, _ = g
    hit = classify(data, c)
    if hit is None:
        return 0
    role, folder, name = hit
    sid = data.get("session_id")
    if not H.marker_file(c, sid):
        return 0
    tp = data.get("transcript_path")
    extra = {"scratchpad_dir": data.get("scratchpad_dir") or None,
             "memory_dir": os.path.join(os.path.dirname(tp), "memory") if isinstance(tp, str) and tp else None}
    # A pending marker first, before the ledger lock: if anything below fails (lock busy,
    # no reservation, stray), the guard still knows this is a structure session and refuses
    # its external effects. A successful attach replaces it with the marker.
    try:
        write_json(H.pending_file(c, sid), {"pending": True, "role": role, "name": name,
                                            "cwd": folder, "t": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                                            **extra})
    except OSError:
        pass
    L = H.lib()
    cfg = H.config()
    by = L.by_tool("hook", sid, role)
    res = {}

    def stray(st, why):
        res["stray"] = why
        return [L.ev("stray", f"stray:{sid}", sid=sid, name=name, role=role, cwd=folder,
                     source=data.get("source"), why=why)]

    def marker_for(t, n):
        m = {"role": role, "task": t.id, "plan": t.plan, "n": n, "name": name, "cwd": folder}
        m.update(extra)
        return m

    def build(st):
        lines = []
        # 1. this session id already has an attempt (resume, compact): no new attempt or ack
        mine = [(t, a) for t in st.tasks.values() for a in t.attempts if a.get("sid") == sid]
        if mine:
            t, a = mine[-1]
            current = t.attempt is a and not t.relaunched and t.state not in L.TERMINAL
            if current:
                # a run that died between the attempt line and the rest: fill what is missing
                rid = a.get("rid")
                r = st.reserves.get(rid) if rid else None
                if r is not None and not r["ack"]:
                    lines.append(L.ev("ack", f"{rid}:ack", rid=rid, task=t.id, sid=sid))
                if t.state == "reserved":
                    lines.append(L.st_line(t.id, "reserved", "active", "ack (SessionStart)",
                                           f"{rid or a['key']}:active"))
            for r in st.open_reserves("wake"):
                rl = r["line"]
                if rl.get("sid") == sid:
                    lines.append(L.ev("wake-ack", f"{rl['rid']}:wake-ack", rid=rl["rid"], sid=sid,
                                      task=t.id))
            if current:
                res["marker"] = (marker_for(t, int(a["n"])), None)
            return lines
        # 2. the open launch reservation of this name: its launch line must name this rid,
        #    task, try, name, folder and this full session id (no short ids)
        cands, hits = [], []
        for r in st.open_reserves("launch"):
            rl = r["line"]
            t = st.tasks.get(rl.get("task") or "")
            if rl.get("name") != name or t is None or t.role != role:
                continue
            cands.append(r)
            ln = r["launch"]
            if (ln and all(ln.get(k) == rl.get(k) for k in ("rid", "name", "task", "try"))
                    and ln.get("cwd") and H.real(ln["cwd"]) == folder and ln.get("sid") == sid):
                hits.append((r, t))
        if len(hits) > 1:
            res["pending"] = True  # ambiguous: no ledger line; chief sees the reservations unacked
            return []
        if not hits and any(r["launch"] is None for r in cands):
            res["pending"] = True  # the launch line is not written yet: jflow inbox attaches later
            return []
        if not hits and cands:
            return stray(st, "launch record names another session id or folder")
        if hits:
            r, t = hits[0]
            why = L.attach_refusal(st, t)
            if why:  # cancelled, closed or held while this session was starting
                return stray(st, f"launched for a task that ended meanwhile: {why}")
            rl = r["line"]
            n = len(t.attempts) + 1
            lines.append(L.mk("attempt", f"{rl['rid']}:attempt", task=t.id, n=n, rid=rl["rid"],
                              name=name, sid=sid,
                              engine="claude", model=data.get("model"), agent_type=f"jflow-{role}",
                              cwd=folder, source=data.get("source") or "startup"))
            lines.append(L.ev("ack", f"{rl['rid']}:ack", rid=rl["rid"], task=t.id, sid=sid))
            if t.state == "reserved":
                lines.append(L.st_line(t.id, "reserved", "active", "ack (SessionStart)",
                                       f"{rl['rid']}:active"))
            res["marker"] = (marker_for(t, n), f"{rl['rid']}:attempt")
            return lines
        # 3. the same name is live under another session id: a copy. A self-registered
        #    chief or idea after /clear (source "clear") gets a new id on purpose.
        manual_clear = role in SELF_REGISTER and data.get("source") == "clear"
        for t in ([] if manual_clear else st.tasks.values()):
            a = t.attempt
            if (a and a.get("name") == name and a.get("sid") and a.get("sid") != sid
                    and t.state not in L.TERMINAL and not t.relaunched):
                return stray(st, f"name {name} is attempt {a.get('n')} of {t.id} ({a.get('sid')})")
        # 4. chief and idea register themselves; any other role without a reservation is stray
        if role not in SELF_REGISTER:
            return stray(st, "no open reservation for this name")
        if role == "chief":
            pid, tid, ttype = "chief", "chief", "chief"
        else:
            pid = os.path.basename(folder)
            tid, ttype = f"{pid}.design", "design"
        if pid not in st.plans:
            lines.append(L.mk("plan", f"manual:plan:{pid}", plan=pid, goal=f"{role} session (manual)",
                              done_when=[], paths=[], deps=[], risk="normal", order=None, repo=None,
                              plan_model=None, plan_model_why=None, hold=True, legacy=False,
                              rehearsal=False, manual=True))
        t = st.tasks.get(tid)
        if t is None:
            lines.append(L.mk("task", f"manual:task:{tid}", task=tid, plan=pid, type=ttype, role=role,
                              risk=None, target=None, input=[], output=None, parent=None,
                              engine="claude", model=None, effort=None, hold=True, legacy=False,
                              manual=True))
            n = 1
        else:
            if t.role != role:
                return stray(st, f"task {tid} belongs to role {t.role}")
            n = len(t.attempts) + 1
        key = f"manual:{sid}:attempt"
        lines.append(L.mk("attempt", key, task=tid, n=n, name=name, sid=sid, engine="claude",
                          model=data.get("model"), agent_type=f"jflow-{role}", cwd=folder,
                          source=data.get("source") or "startup", manual=True))
        res["marker"] = ({"role": role, "task": tid, "plan": pid, "n": n, "name": name,
                          "cwd": folder, **extra}, key)
        return lines

    out = L.commit(cfg, build, by, wait=H.LOCK_WAIT)
    if res.get("pending"):
        # the pending marker written above stays: the guard refuses external effects and
        # writes outside the folder until jflow inbox attaches this session
        print(f"jflow: the ledger tool is {H.JFLOW_BIN}")
        print(f"jflow: run `{H.JFLOW_BIN} inbox` first. Format rules: {H.MD_FORMAT}")
        return 0
    if "stray" in res and role == "chief":
        print(f"jflow: this session is NOT attached as chief: {res['stray']}.")
        print(f"jflow: do no chief work here; tell the user. `{H.JFLOW_BIN} whoami` shows the identity.")
    if "stray" in res or "marker" not in res:
        return 0
    marker, key = res["marker"]
    if key is not None and key not in out.state.keys:
        return 0  # the attempt line is not in the ledger: no marker (jflow inbox can attach)
    old = L.read_marker(cfg, sid)
    if old and old.get("task") == marker["task"] and str(old.get("n")) == str(marker["n"]):
        old.update({k: v for k, v in extra.items() if v})
        marker = old
    L.write_marker(cfg, sid, marker)
    try:
        os.remove(H.pending_file(c, sid))
    except OSError:
        pass
    print(f"jflow: task {marker['task']} ({marker['role']}), attempt {marker['n']}, session {name}.")
    print(f"jflow: the ledger tool is {H.JFLOW_BIN}")
    print(f"jflow: run `{H.JFLOW_BIN} inbox` first. Format rules: {H.MD_FORMAT}")
    if role == "chief":
        print(f"jflow: chief mailbox: {len(L.chief_unread(out.state))} unread.")
        state, pid = L.await_state(cfg, sid)
        if state == "none":
            print(f"jflow: no await is armed: run `{H.JFLOW_BIN} await` as a background command.")
        else:
            print(f"jflow: an await is armed (pid {pid}); the command, when it returns: "
                  f"`{H.JFLOW_BIN} await` as a background command.")
        print("jflow: chief: do the Startup steps of your role card before any other work.")
    return 0


if __name__ == "__main__":
    sys.exit(H.run(main, "jflow_session") if H is not None else 0)
