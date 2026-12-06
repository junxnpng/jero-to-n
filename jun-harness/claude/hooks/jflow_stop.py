#!/usr/bin/env python3
"""Stop hook of the jflow structure (plan 3-3). Sessions without a marker exit 0 at once.

1. Events (msg) for the marker's task without msg-ack, msg-done or msg-drop (not yet received
   through jflow inbox) and not yet shown twice by this hook: block the stop with "<n> jflow events are waiting. Run jflow inbox." (each event
   at most twice; the counts live in the marker's `shown`).
2. Otherwise, when stop_hook_active is false: if STATE.md's fingerprint or the target (the
   document fingerprint, or the HEAD of repo/) differs from the last checkpoint, block once
   per such state and say so.
3. Otherwise, for a task session (not chief, not review) whose task is active or fix: when the
   session's own last ledger line since its last wake-ack or attempt line
   (jflowledger.own_lines) is not a stop line (wait, request, close, question; msg-ack is not
   one), block once per (start line, task state, last own line) and name the stop commands.
   The key lives in the marker's `stopline`; stop_hook_active does not skip this check, so the
   msg-ack of a jflow inbox run after check 1 is still caught.
4. For chief only, after check 1: when its mailbox has unread items or no `jflow await` of this
   session is armed (jflowledger.await_live: the record names this session and the lock is
   held, or an await of this session is starting), block once per state and name the
   commands. The state key (armed or not, and the unread ids) lives in the marker's
   `chiefnag`; it is cleared when nothing is unread and an await is armed, so the next
   missing await blocks again. stop_hook_active does not skip this check.
The folder is always the marker's cwd (the hook input's cwd moves with `cd`). Writes no
ledger line; only the marker's counters change.
"""
import hashlib
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
try:
    import jflow_hooklib as H  # noqa: E402
except Exception:  # noqa: BLE001 - fail open: without the helper nothing is the structure
    H = None

MAX_SHOWN = 2
NO_CHECKPOINT_ROLES = ("chief", "review")
NO_STOPLINE_ROLES = ("chief", "review")
STOPLINE_STATES = ("active", "fix")


def block(reason):
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0


def check_events(L, cfg, sid, m, st, t):
    """1. Events for the task not yet received through jflow inbox, each shown at most twice."""
    shown = m.get("shown") if isinstance(m.get("shown"), dict) else {}
    due = []
    for eid, msg in st.msgs.items():
        if msg["line"].get("task") != t.id or msg["ack"] or msg["done"] or msg["drop"]:
            continue
        if int(shown.get(eid, 0)) < MAX_SHOWN:
            due.append(eid)
    if not due:
        return None
    for eid in due:
        shown[eid] = int(shown.get(eid, 0)) + 1
    m["shown"] = shown
    L.write_marker(cfg, sid, m)
    return f"{len(due)} jflow events are waiting. Run jflow inbox."


def check_checkpoint(L, cfg, sid, m, st, t, data):
    """2. STATE or target moved since the last checkpoint (once per state)."""
    if data.get("stop_hook_active") or m.get("role") in NO_CHECKPOINT_ROLES:
        return None
    folder = m.get("cwd") or ""
    state_fp = L.doc_fp(os.path.join(folder, "STATE.md"))
    word = L.target_word(L.current_target(cfg, st, t))
    cp = t.last("checkpoint")
    if cp is None and state_fp is None and word is None:
        return None
    moved = []
    if state_fp is not None and state_fp != (cp or {}).get("state_fp"):
        moved.append("STATE.md")
    if word is not None and word != L.target_word((cp or {}).get("target")):
        moved.append("the target")
    if not moved:
        return None
    seen = f"{state_fp}:{word}"
    if m.get("nagged") == seen:
        return None
    m["nagged"] = seen
    L.write_marker(cfg, sid, m)
    return (f"{' and '.join(moved)} changed since the last jflow checkpoint. Update STATE.md, "
            "commit, run jflow checkpoint --evidence <path>, then jflow wait or jflow request.")


def check_stopline(L, cfg, sid, m, st, t):
    """3. The session's own last line is a stop line (once per start line, state, last line)."""
    if m.get("role") in NO_STOPLINE_ROLES or t.state not in STOPLINE_STATES:
        return None
    own, _, start_id = L.own_lines(st, sid)
    if own and L.is_stop_line(own[-1], L.HOOK_STOP_EVS, questions=False):
        return None
    key = f"{start_id}:{t.state}:{own[-1].get('id') if own else 'none'}"
    if m.get("stopline") == key:
        return None
    m["stopline"] = key
    L.write_marker(cfg, sid, m)
    return ("End this turn with a stop line: jflow wait --reason <why> (waiting for an event), "
            "jflow request review (work ready), or jflow done. Without one the delivery script "
            "cannot tell that this session stopped, and new events may not wake it.")


def check_chief(L, cfg, sid, m, st):
    """4. Chief: unread mailbox items, or no await armed for this session (once per state)."""
    if m.get("role") != "chief":
        return None
    unread = [it["id"] for it in L.chief_unread(st)]
    live = L.await_live(cfg, sid)
    if not unread and live:
        if m.get("chiefnag"):
            m.pop("chiefnag")
            L.write_marker(cfg, sid, m)
        return None
    key = (("live" if live else "none") + ":"
           + hashlib.sha256("\n".join(unread).encode()).hexdigest()[:12])
    if m.get("chiefnag") == key:
        return None
    m["chiefnag"] = key
    L.write_marker(cfg, sid, m)
    parts = []
    if unread:
        parts.append(f"{len(unread)} unread chief item(s): run {H.JFLOW_BIN} inbox, handle each, "
                     f"then {H.JFLOW_BIN} handled <id>.")
    if not live:
        parts.append(f"No jflow await is armed for this session: run {H.JFLOW_BIN} await as a "
                     "background command (run_in_background), then end the turn.")
    return " ".join(parts)


def main():
    g = H.gate(need_marker=True)
    if g is None:
        return 0
    data, c, m = g
    L = H.lib()
    cfg = H.config()
    sid = data.get("session_id")
    st = L.load(cfg)
    t = st.tasks.get(m.get("task") or "")
    if t is None:
        return 0
    reason = (check_events(L, cfg, sid, m, st, t)
              or check_chief(L, cfg, sid, m, st)
              or check_checkpoint(L, cfg, sid, m, st, t, data)
              or check_stopline(L, cfg, sid, m, st, t))
    return block(reason) if reason else 0


if __name__ == "__main__":
    sys.exit(H.run(main, "jflow_stop") if H is not None else 0)
