"""Shared helpers of the jflow hooks (jflow_session, jflow_stop, jflow_stopfail, jflow_guard,
jflow_prompt).

These hooks load in every Claude session on the machine. The fast path (no config, config
disabled, no marker for this session) uses only json/os/sys, writes nothing and prints
nothing. The ledger library (`../jflow/lib/jflowledger.py`) is imported only after the gate.

Every hook runs as `sys.exit(run(main, name))`. main() returns the exit code; a deny (2) is
a returned value, so the catch-all never eats it. Any other exception is logged as one line
in <data_root>/run/hook-errors.log (only when that folder already exists) and the hook exits
0 (fail open). SystemExit and KeyboardInterrupt are not caught.
"""
import json
import os
import sys

sys.dont_write_bytecode = True  # never leave __pycache__ in the installed (dist) tree

HERE = os.path.dirname(os.path.realpath(__file__))
# The jflow folder beside hooks/: <dir>/jflow in a built tree where hooks/ and jflow/ are
# siblings, else <dir>/files/jflow in a feature folder (harness/jflow/{hooks,files/jflow}),
# which is where an installed hook resolves to.
JFLOW_DIR = os.path.normpath(os.path.join(HERE, "..", "jflow"))
if not os.path.isdir(JFLOW_DIR):
    JFLOW_DIR = os.path.normpath(os.path.join(HERE, "..", "files", "jflow"))
LIB = os.path.join(JFLOW_DIR, "lib")
JFLOW_BIN = os.path.join(JFLOW_DIR, "bin", "jflow")
MD_FORMAT = os.path.join(JFLOW_DIR, "docs", "md-format.md")
LOCK_WAIT = 2.0   # ledger lock wait of a hook (plan 2-1)
GIT_WAIT = 3      # sub-command timeout (plan 3)

_ctx = {"run": None, "hook": "jflow"}


def expand(p):
    return os.path.expanduser(os.path.expandvars(p)) if isinstance(p, str) else p


def read_input():
    """The hook JSON from stdin, or None when it is not a JSON object."""
    try:
        data = json.loads(sys.stdin.read() or "null")
    except (ValueError, UnicodeDecodeError):
        return None
    return data if isinstance(data, dict) else None


def raw_config():
    """The config dict when the file exists, parses, is enabled and has a data_root; else
    None. Same lookup as jflowledger.config_path: $JFLOW_CONFIG, else ~/.config/jflow/config.json."""
    path = os.environ.get("JFLOW_CONFIG") or os.path.join(
        os.environ.get("HOME") or os.path.expanduser("~"), ".config/jflow/config.json")
    try:
        with open(path, encoding="utf-8") as f:
            c = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(c, dict) or c.get("enabled") is not True or not c.get("data_root"):
        return None
    _ctx["run"] = os.path.join(expand(c["data_root"]), "run")
    return c


def marker_file(c, sid):
    """run/sessions/<sid>.json, with the same id check as jflowledger.marker_path; else None."""
    if not isinstance(sid, str) or not sid or len(sid) > 128 or not sid.isascii():
        return None
    if not all(ch.isalnum() or ch in "_.-" for ch in sid):
        return None
    return os.path.join(expand(c["data_root"]), "run", "sessions", sid + ".json")


def pending_file(c, sid):
    """run/pending/<sid>.json: a structure session that SessionStart could not attach yet (its
    launch line was not written). Kept apart from run/sessions/ so the jflow tool never takes it
    for a marker; the guard reads it when there is no marker."""
    p = marker_file(c, sid)
    if not p:
        return None
    return os.path.join(os.path.dirname(os.path.dirname(p)), "pending", os.path.basename(p))


def read_pending_raw(c, sid):
    return _read_json(pending_file(c, sid))


def read_state(p):
    """("missing", None) when there is no file, ("ok", dict) when it reads as a JSON object,
    ("bad", None) when the file is there but cannot be read (permission, broken JSON)."""
    if not p or not os.path.lexists(p):
        return "missing", None
    m = _read_json(p)
    return ("ok", m) if m is not None else ("bad", None)


def read_marker_raw(c, sid):
    return _read_json(marker_file(c, sid))


def _read_json(p):
    if not p:
        return None
    try:
        with open(p, encoding="utf-8") as f:
            m = json.load(f)
    except (OSError, ValueError):
        return None
    return m if isinstance(m, dict) else None


def gate(need_marker=True):
    """(data, raw config, marker or None) when the hook has work to do, else None."""
    data = read_input()
    if data is None:
        return None
    c = raw_config()
    if c is None:
        return None
    m = None
    if need_marker:
        m = read_marker_raw(c, data.get("session_id"))
        if m is None:
            return None
    return data, c, m


def lib():
    """Import jflowledger from the jflow tree next to the hooks folder."""
    if LIB not in sys.path:
        sys.path.insert(0, LIB)
    import jflowledger  # noqa: E402
    return jflowledger


def config():
    """The parsed jflowledger.Config (after the gate)."""
    return lib().load_config()


def log_error(text):
    run = _ctx.get("run")
    if not run or not os.path.isdir(run):
        return
    try:
        from datetime import datetime, timedelta, timezone
        t = datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="seconds")
        line = f"{t} {_ctx['hook']} {' '.join(str(text).split())[:400]}\n"
        with open(os.path.join(run, "hook-errors.log"), "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:  # noqa: BLE001 - logging never fails the hook
        pass


def run(main, name):
    _ctx["hook"] = name
    try:
        rc = main()
    except Exception as e:  # noqa: BLE001 - fail open: one log line, exit 0
        log_error(f"{type(e).__name__}: {e}")
        rc = 0
    return rc if isinstance(rc, int) else 0


def real(p, base=None):
    if not isinstance(p, str) or not p:
        return None
    p = expand(p)
    if base and not os.path.isabs(p):
        p = os.path.join(base, p)
    return os.path.realpath(p)


def under(path, root):
    return bool(path and root) and (path == root or path.startswith(root.rstrip(os.sep) + os.sep))
