#!/usr/bin/env python3
"""StopFailure hook of the jflow structure (plan 3-2; no matcher). Sessions without a marker
exit 0 at once.

The field that names the failure kind is not confirmed yet, so the raw stdin is kept in
run/stopfail-raw.jsonl, and the kind is `limit` when the input, without its free-text fields
(FREE_TEXT: the last messages, prompt, title, paths), contains "rate_limit", else `failure`. Inside the ledger lock it checks that the marker is still its task's current
attempt (same session id and attempt number as the last attempt line, no relaunch after it,
task not closed). Only then does it write event(stop, reason, raw), on a limit move an active
task to stopped-limit, and, after those lines are in the ledger, write run/limit-stop.json
(t, sid, model). A late notice of an earlier attempt keeps only its raw line.
run/limits.json (the status line's file) is never touched.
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

# Fields that carry text a model or user wrote (or paths), not the failure: "rate_limit" in
# them says nothing about why the turn stopped. The real field names are not confirmed yet.
FREE_TEXT = {"last_assistant_message", "last_user_message", "prompt",
             "transcript_path", "cwd", "session_title", "session_name", "scratchpad_dir"}


def failure_kind(data):
    rest = {k: v for k, v in data.items() if k not in FREE_TEXT}
    return "limit" if "rate_limit" in json.dumps(rest, ensure_ascii=False) else "failure"


def main():
    raw = sys.stdin.read()
    try:
        data = json.loads(raw or "null")
    except ValueError:
        return 0
    if not isinstance(data, dict):
        return 0
    c = H.raw_config()
    if c is None:
        return 0
    sid = data.get("session_id")
    m = H.read_marker_raw(c, sid)
    if m is None:
        return 0
    L = H.lib()
    cfg = H.config()
    now = L.now_iso()
    os.makedirs(cfg.run, exist_ok=True)
    with open(os.path.join(cfg.run, "stopfail-raw.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": now, "sid": sid, "raw": raw[:20000]}, ensure_ascii=False) + "\n")
    reason = failure_kind(data)
    tid = m.get("task")
    digest = hashlib.sha256(raw.encode("utf-8", "replace")).hexdigest()[:12]
    model = data.get("model") if isinstance(data.get("model"), str) else None

    res = {}

    def build(st):
        t = st.tasks.get(tid or "")
        if t is None:
            return []
        a = t.attempt
        if (not a or a.get("sid") != sid or str(a.get("n")) != str(m.get("n")) or t.relaunched
                or t.state in L.TERMINAL):
            return []  # an earlier attempt's notice: the raw line above is all it leaves
        res["model"] = a.get("model")
        lines = [L.ev("stop", f"stop:{sid}:{digest}", task=t.id, sid=sid, n=m.get("n"),
                      reason=reason, raw=raw[:2000])]
        if reason == "limit" and t.state == "active":
            lines.append(L.st_line(t.id, "active", "stopped-limit", "StopFailure: rate limit",
                                   f"stop:{sid}:{digest}:state"))
        return lines

    out = L.commit(cfg, build, L.by_tool("hook", sid, m.get("role")), wait=H.LOCK_WAIT)
    if reason == "limit" and "model" in res and f"stop:{sid}:{digest}" in out.state.keys:
        path = os.path.join(cfg.run, "limit-stop.json")
        tmp = f"{path}.tmp{os.getpid()}"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"t": now, "sid": sid, "model": model or res["model"]}, f)
            f.write("\n")
        os.replace(tmp, path)
    return 0


if __name__ == "__main__":
    sys.exit(H.run(main, "jflow_stopfail") if H is not None else 0)
