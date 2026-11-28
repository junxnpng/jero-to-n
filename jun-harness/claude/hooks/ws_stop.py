#!/usr/bin/env python3
"""Stop hook of the ws structure (plan 3-3). Sessions without a marker exit 0 at once.

1. Events (msg) for the marker's task without msg-ack, msg-done or msg-drop (not yet received
   through ws inbox) and not yet shown twice by this hook: block the stop with "<n> ws events are waiting. Run ws inbox." (each event
   at most twice; the counts live in the marker's `shown`).
2. Otherwise, when stop_hook_active is false: if STATE.md's fingerprint or the target (the
   document fingerprint, or the HEAD of repo/) differs from the last checkpoint, block once
   per such state and say so.
The folder is always the marker's cwd (the hook input's cwd moves with `cd`). Writes no
ledger line; only the marker's counters change.
"""
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
try:
    import ws_hooklib as H  # noqa: E402
except Exception:  # noqa: BLE001 - fail open: without the helper nothing is the structure
    H = None

MAX_SHOWN = 2
NO_CHECKPOINT_ROLES = ("chief", "review")


def block(reason):
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0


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
    shown = m.get("shown") if isinstance(m.get("shown"), dict) else {}
    # 1. waiting events
    due = []
    for eid, msg in st.msgs.items():
        if msg["line"].get("task") != t.id or msg["ack"] or msg["done"] or msg["drop"]:
            continue
        if int(shown.get(eid, 0)) < MAX_SHOWN:
            due.append(eid)
    if due:
        for eid in due:
            shown[eid] = int(shown.get(eid, 0)) + 1
        m["shown"] = shown
        L.write_marker(cfg, sid, m)
        return block(f"{len(due)} ws events are waiting. Run ws inbox.")
    # 2. STATE or target moved since the last checkpoint (once per state)
    if data.get("stop_hook_active") or m.get("role") in NO_CHECKPOINT_ROLES:
        return 0
    folder = m.get("cwd") or ""
    state_fp = L.doc_fp(os.path.join(folder, "STATE.md"))
    word = L.target_word(L.current_target(cfg, st, t))
    cp = t.last("checkpoint")
    if cp is None and state_fp is None and word is None:
        return 0
    moved = []
    if state_fp is not None and state_fp != (cp or {}).get("state_fp"):
        moved.append("STATE.md")
    if word is not None and word != L.target_word((cp or {}).get("target")):
        moved.append("the target")
    if not moved:
        return 0
    seen = f"{state_fp}:{word}"
    if m.get("nagged") == seen:
        return 0
    m["nagged"] = seen
    L.write_marker(cfg, sid, m)
    return block(f"{' and '.join(moved)} changed since the last ws checkpoint. Update STATE.md, "
                 "commit, run ws checkpoint --evidence <path>, then ws wait or ws request.")


if __name__ == "__main__":
    sys.exit(H.run(main, "ws_stop") if H is not None else 0)
