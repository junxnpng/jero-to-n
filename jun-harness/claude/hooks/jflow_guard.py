#!/usr/bin/env python3
"""PreToolUse hook of the jflow structure (plan 3-4; matcher
Edit|Write|MultiEdit|NotebookEdit|Bash|EnterWorktree). Sessions without a marker exit 0 at
once with no output.

File tools: the real path (links and ../ resolved) must be under the marker's work folder,
the role's `write` paths from the config, the session's scratchpad folder, $CLAUDE_JOB_DIR,
the session's project memory folder (memory/ next to the transcript) or ~/.claude/locks/.
The ledger file and run/ are always refused. A review session may write only its folder's
out/ and the scratch, memory and lock places.

Bash (simple commands split as in git_push_guard.segments, with leading VAR=value words and
wrappers such as env, timeout, nice, stdbuf, ionice, setsid, xargs and their options dropped):
refused are `claude` with --bg/--background/stop/kill/rm/respawn/--resume/-r/-c/--continue/
--fork-session; a command naming the ledger file whose first
word is not `jflow`; `git push` and `gh pr create` unless
  - the marker is still its task's current attempt in the ledger (jflowledger.check_current:
    same session id and attempt number as the last attempt line, no relaunch after it, task
    not closed), the task is not on hold and is in an effect state (pr-create: go-given), and
  - an effect-begin of this attempt and kind is open, and
  - for pr-create: the effect carries the qid of the current valid PR GO (jflowledger.approved_go)
    and that GO's repo, base SHA and head; repo/ is still at that target; and the call names
    its target explicitly (--repo, --base, --head) as that repo, base branch and a local
    branch at that head. A call whose target cannot be told is refused.
A command that does not parse is let through. When the check of a push or PR itself fails
(the ledger cannot be read, the ledger library does not load), the command is refused: the
gate of an external effect stays shut (outside the structure every hook still fails open).

Not checked in stage 1: rig runs. `jflow effect begin --what rig` records a rig effect, but no
hook ties a rig command to it; rig use stays under rules/rig.md and the lock files.

EnterWorktree: refused (structure sessions work in ./repo with git -C).

A session with only a pending marker (run/pending/<sid>.json: SessionStart saw a structure
session but could not attach it yet) may write only its work folder and the scratch, memory
and lock places, and may not push or open a PR, until jflow inbox attaches it.

When this session's marker (or pending marker) file is there but cannot be read, git push and
gh pr create are refused and everything else passes. When the helper module cannot be
loaded, a short check without it (config enabled, a marker
or pending marker for this session id) still refuses git push and gh pr create in a
structure session; everything else passes. Outside the structure nothing changes.

A refusal is exit 2 with one line on stderr.
"""
import json
import os
import re
import shlex
import sys
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
try:
    import jflow_hooklib as H  # noqa: E402
except Exception:  # noqa: BLE001 - fail open: without the helper nothing is the structure
    H = None

FILE_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
CLAUDE_BAD = {"--bg", "--background", "stop", "kill", "rm", "respawn", "--resume", "-r", "-c",
              "--continue", "--fork-session"}
SEPARATORS = {";", "&&", "||", "|", "&", "|&", "(", ")"}
# Commands that run another command, with their options that take a value.
WRAPPERS = {"env": {"-u", "--unset", "-C", "--chdir", "-S", "--split-string"},
            "command": set(), "time": {"-f", "--format", "-o", "--output"}, "nohup": set(),
            "exec": {"-a"}, "sudo": {"-u", "--user", "-g", "--group", "-C", "-D", "-h", "-p"},
            "timeout": {"-s", "--signal", "-k", "--kill-after"},
            "nice": {"-n", "--adjustment"},
            "stdbuf": {"-i", "-o", "-e", "--input", "--output", "--error"},
            "ionice": {"-c", "--class", "-n", "--classdata", "-p", "--pid", "-P", "--pgid",
                       "-u", "--uid"},
            "setsid": set(), "chrt": {"-T", "-P", "-D"}, "taskset": set(),
            "xargs": {"-a", "--arg-file", "-d", "--delimiter", "-E", "-I", "-L", "-n",
                      "--max-args", "-P", "--max-procs", "-s", "--max-chars"}}
# Wrappers that take positional words before the command (timeout DURATION, chrt PRIO,
# taskset MASK).
WRAPPER_ARGS = {"timeout": 1, "chrt": 1, "taskset": 1}
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
GH_OPTS_WITH_VALUE = {"-R", "--repo", "--hostname"}
# gh pr create's options (gh pr create --help, plus the inherited -R/--repo and the flags of
# newer gh releases). The guard reads the target only in the forms `-B main`, `--base main`
# and `--base=main`; anything else that could name or hide a target is refused.
PR_TARGET_OPTS = {"-R": "repo", "--repo": "repo", "-B": "base", "--base": "base",
                  "-H": "head", "--head": "head"}
PR_VALUE_SHORT = set("aBbFHlmprtTR")
PR_BOOL_SHORT = set("dfweh")
PR_VALUE_LONG = {"--assignee", "--base", "--body", "--body-file", "--head", "--label",
                 "--milestone", "--project", "--recover", "--reviewer", "--title", "--template",
                 "--repo"}
PR_BOOL_LONG = {"--draft", "--fill", "--fill-first", "--fill-verbose", "--no-maintainer-edit",
                "--web", "--editor", "--dry-run", "--help"}
NAME_TARGET = ("run gh pr create from ./repo of your work folder with --repo <host>/<owner>/<name> "
               "of the approved repo, --base <approved base> and --head <owner>:<branch> "
               "pushed at the approved head.")
LS_REMOTE_WAIT = 5


def deny(msg):
    print(f"Blocked by jflow_guard: {msg}", file=sys.stderr)
    return 2


# ---------------------------------------------------------------- shell parsing
# segments() and strip_prefix() are copied from git_push_guard.py (plan 3-4).

def segments(command):
    """Split a shell command into simple commands (token lists); None if it does not parse."""
    lex = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    try:
        tokens = list(lex)
    except ValueError:
        return None
    out, cur, skip = [], [], False
    for t in tokens:
        if skip:  # the target of a redirection
            skip = False
        elif t in SEPARATORS:
            if cur:
                out.append(cur)
            cur = []
        elif set(t) <= set("<>&|"):  # a redirection: drop it, its fd number and its target
            if cur and cur[-1].isdigit():
                cur.pop()
            skip = True
        else:
            cur.append(t)
    if cur:
        out.append(cur)
    return out


def strip_prefix(tokens):
    """Drop leading VAR=value words and wrappers (env, timeout, nice, ...) with their options
    and positional words, so the command they run comes first."""
    i, n = 0, len(tokens)
    while i < n:
        t = tokens[i]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t):
            i += 1
            continue
        w = os.path.basename(t)
        if w not in WRAPPERS:
            break
        i += 1
        while i < n and tokens[i].startswith("-") and tokens[i] != "-":
            if tokens[i] == "--":
                i += 1
                break
            i += 2 if tokens[i] in WRAPPERS[w] else 1
        i += WRAPPER_ARGS.get(w, 0)
    return tokens[i:]


def is_claude_launch(tokens):
    if not tokens or os.path.basename(tokens[0]) != "claude":
        return False
    return any(a in CLAUDE_BAD or a.startswith("--resume=") for a in tokens[1:])


def is_git_push(tokens):
    if not tokens or os.path.basename(tokens[0]) != "git":
        return False
    i = 1
    while i < len(tokens) and tokens[i].startswith("-"):
        i += 2 if tokens[i] in GIT_OPTS_WITH_VALUE else 1
    return i < len(tokens) and tokens[i] == "push"


def is_gh_pr_create(tokens):
    if not tokens or os.path.basename(tokens[0]) != "gh":
        return False
    words, i = [], 1
    while i < len(tokens) and len(words) < 2:
        if tokens[i].startswith("-"):
            i += 2 if tokens[i] in GH_OPTS_WITH_VALUE else 1
            continue
        words.append(tokens[i])
        i += 1
    return words == ["pr", "create"]


# ---------------------------------------------------------------- checks

def allowed_roots(c, m, data):
    role = m.get("role")
    folder = H.real(m.get("cwd"))
    roots = []
    if role == "review":
        roots.append(os.path.join(folder, "out") if folder else None)
    elif m.get("pending"):
        roots.append(folder)  # not attached yet: no role write paths
    else:
        roots.append(folder)
        roots += [H.real(p) for p in ((c.get("roles") or {}).get(role) or {}).get("write", [])]
    roots.append(H.real(m.get("scratchpad_dir")))
    roots.append(H.real(os.environ.get("CLAUDE_JOB_DIR")))
    mem = m.get("memory_dir")
    tp = data.get("transcript_path")
    if not mem and isinstance(tp, str) and tp:
        mem = os.path.join(os.path.dirname(tp), "memory")
    roots.append(H.real(mem))
    roots.append(H.real(os.path.join(os.environ.get("HOME") or os.path.expanduser("~"),
                                     ".claude", "locks")))
    return [r for r in roots if r]


def check_file(c, m, data):
    ti = data.get("tool_input") or {}
    p = ti.get("file_path") or ti.get("notebook_path")
    if not isinstance(p, str) or not p:
        return 0
    base = data.get("cwd") if isinstance(data.get("cwd"), str) else m.get("cwd")
    rp = H.real(p, base)
    droot = H.expand(c["data_root"])
    ledger = H.real(os.path.join(droot, "ledger.jsonl"))
    run = H.real(os.path.join(droot, "run"))
    if rp == ledger or H.under(rp, run):
        return deny(f"{p} is the jflow ledger or its run folder; only the jflow tool writes there.")
    for r in allowed_roots(c, m, data):
        if H.under(rp, r):
            return 0
    where = "out/ of your review folder" if m.get("role") == "review" else "your work folder"
    return deny(f"{p} is outside {where} and the paths your role may write ({m.get('role')}).")


def open_effect(st, m, sid, what):
    """The effect-begin line of this attempt, of this kind, without done or resolve."""
    for f in st.effects.values():
        b = f["begin"]
        if (b and b.get("task") == m.get("task") and b.get("what") == what
                and str(b.get("n")) == str(m.get("n")) and b.get("sid", sid) == sid
                and not f["done"] and not f["resolve"]):
            return b
    return None


def pr_call_target(toks):
    """({repo, base, head}, None) as gh pr create reads its options, or (None, why) when the
    call uses a form the guard does not read: a target value glued to a short option
    (-Bmain, -dB), a target given twice, an unknown option, or a stray word."""
    out, i, words = {}, 1, ["pr", "create"]
    while i < len(toks):
        tk = toks[i]
        i += 1
        if words and tk == words[0]:
            words.pop(0)
            continue
        if tk.startswith("--"):
            opt, eq, val = tk.partition("=")
            if opt not in PR_VALUE_LONG and opt not in PR_BOOL_LONG:
                return None, f"unknown option {tk}"
            if opt in PR_BOOL_LONG:
                if eq:
                    return None, f"{tk} takes no value"
                continue
            if not eq:
                if i >= len(toks):
                    return None, f"{opt} without a value"
                val, i = toks[i], i + 1
        elif tk.startswith("-") and len(tk) > 1:
            flags = tk[1:]
            if len(flags) > 1:
                # grouped or glued short options (as pflag reads them): no target may hide here
                if set(flags) & set("RBH"):
                    return None, f"{tk}: give -R/-B/-H as a separate word with its value"
                for j, f in enumerate(flags):
                    if f in PR_BOOL_SHORT:
                        continue
                    if f not in PR_VALUE_SHORT:
                        return None, f"unknown option {tk}"
                    if j == len(flags) - 1:
                        if i >= len(toks):
                            return None, f"-{f} without a value"
                        i += 1  # the last short option takes the next word
                    break  # the rest of the word is this option's value
                continue
            opt = tk
            if flags in PR_BOOL_SHORT:
                continue
            if flags not in PR_VALUE_SHORT:
                return None, f"unknown option {tk}"
            if i >= len(toks):
                return None, f"{opt} without a value"
            val, i = toks[i], i + 1
        else:
            return None, f"unexpected word {tk}"
        key = PR_TARGET_OPTS.get(opt)
        if key:
            if key in out:
                return None, f"the {key} is given twice"
            out[key] = val
    return out, None


def repo_words(url):
    """The host/owner/name words of a repo given as a URL, scp-like address, path or OWNER/NAME."""
    u = (url or "").strip()
    u = re.sub(r"^[a-z+]+://", "", u)
    u = re.sub(r"^[^@/]+@", "", u)  # user@ of ssh
    u = u.replace(":", "/")
    u = re.sub(r"\.git/?$", "", u).strip("/")
    return [x for x in u.split("/") if x]


def remote_heads(url, names):
    """{branch: sha} of refs/heads/<name> on the remote, from git ls-remote; None on failure."""
    import subprocess  # only here: keeps the hook's start fast outside the structure
    try:
        r = subprocess.run(["git", "ls-remote", "--", url] + [f"refs/heads/{n}" for n in names],
                           capture_output=True, text=True, timeout=LS_REMOTE_WAIT,
                           env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode != 0:
        return None
    out = {}
    for line in r.stdout.splitlines():
        sha, _, ref = line.partition("\t")
        if ref.startswith("refs/heads/") and ref[len("refs/heads/"):] in names:
            out[ref[len("refs/heads/"):]] = sha.strip()
    return out


def check_pr_target(L, cfg, st, t, b, toks):
    """None when this gh pr create call opens the PR the user approved, else why not."""
    q = L.approved_go(st, t)
    if q is None or b.get("qid") != q["line"].get("qid"):
        return ("the open pr-create effect is not for the current valid PR GO; run jflow effect "
                "begin --what pr-create again after the GO.")
    qt = L.go_target(q)
    eff = {"repo": b.get("repo"), "base": qt.get("base"), "base_sha": b.get("base_sha"),
           "head": b.get("head")}
    if not L.same_target(qt, eff):
        return "the open pr-create effect does not carry the approved target; ask chief."
    now = L.current_target(cfg, st, t)
    if not L.same_target(qt, now):
        return (f"repo/ (head {now.get('head')}, base {now.get('base_sha')}) is not the approved "
                f"target (head {qt.get('head')}, base {qt.get('base_sha')}); do not open the PR, "
                "run jflow request review again.")
    call, bad = pr_call_target(toks)
    if call is None:
        return f"the gh pr create call cannot be read ({bad}); " + NAME_TARGET
    if not all(call.get(k) for k in ("repo", "base", "head")):
        return "the PR target is not named; " + NAME_TARGET
    # base repository: host, owner and name, all three named
    cw, aw = repo_words(call["repo"]), repo_words(qt.get("repo"))
    if len(cw) != 3 or len(aw) < 3:
        return f"--repo {call['repo']} does not name host/owner/name; " + NAME_TARGET
    if cw != aw[-3:]:
        return f"--repo {call['repo']} is not the approved repo {qt.get('repo')}; " + NAME_TARGET
    base = qt.get("base") or "main"
    if call["base"] != base:
        return f"--base {call['base']} is not the approved base {base}."
    # head repository: owner:branch in the approved repo
    owner, sep, branch = call["head"].partition(":")
    if not sep or not branch:
        return f"--head {call['head']} does not name its owner; " + NAME_TARGET
    if owner != aw[-2]:
        return (f"--head {call['head']}: owner {owner} is not the approved repo's owner "
                f"{aw[-2]}; " + NAME_TARGET)
    # both refs on the remote, now
    refs = remote_heads(qt.get("repo"), [base, branch])
    if refs is None:
        return f"could not read the remote refs of {qt.get('repo')} (git ls-remote); no PR now."
    if refs.get(base) != qt.get("base_sha"):
        return (f"the remote base {base} is at {refs.get(base)}, not the approved base "
                f"{qt.get('base_sha')}; run jflow request review again.")
    if refs.get(branch) != qt.get("head"):
        return (f"the remote branch {branch} is at {refs.get(branch)}, not the approved head "
                f"{qt.get('head')}; push the approved head or run jflow request review again.")
    return None


def check_attempt(L, st, m, sid, kind):
    """None when this marker is its task's current attempt and may begin effects, else why not
    (the same judgement as jflowledger.check_current, plus hold and the effect states)."""
    ident = SimpleNamespace(task=m.get("task"), sid=sid, n=m.get("n"))
    try:
        t, _n = L.check_current(st, ident)
    except L.JflowError as e:
        return None, str(e).removeprefix("jflow: ")
    if t.hold:
        return None, f"{t.id} is on hold; no external effects."
    states = ("go-given",) if kind == "pr-create" else L.EFFECT_STATES
    if t.state not in states:
        return None, f"{t.id} is {t.state}; {kind} only in {', '.join(states)}."
    return t, None


def check_bash(c, m, data):
    cmd = (data.get("tool_input") or {}).get("command")
    if not isinstance(cmd, str) or not cmd.strip():
        return 0
    segs = segments(cmd)
    if segs is None:
        return 0
    droot = H.expand(c["data_root"])
    ledger_names = {os.path.join(droot, "ledger.jsonl"),
                    H.real(os.path.join(droot, "ledger.jsonl"))}
    sid = data.get("session_id")
    # The ledger path may appear only as an argument of `jflow` (a redirection target is not in
    # any segment, so it counts as a use outside jflow).
    for n in ledger_names:
        if n and n in cmd:
            in_jflow = sum(tok.count(n) for seg in segs for tok in seg
                        if strip_prefix(seg) and os.path.basename(strip_prefix(seg)[0]) == "jflow")
            if cmd.count(n) > in_jflow:
                return deny("the ledger file is written and read only through jflow.")
    for seg in segs:
        toks = strip_prefix(seg)
        if not toks:
            continue
        if is_claude_launch(toks):
            return deny("jflow sessions do not start, stop, resume or respawn sessions; "
                        "chief uses jflow stop / jflow relaunch.")
        kind = "push" if is_git_push(toks) else ("pr-create" if is_gh_pr_create(toks) else None)
        if kind:
            if m.get("pending"):
                return deny(f"this session is not attached to its task yet; run jflow inbox first "
                            f"(no {kind} before that).")
            try:
                why = check_effect(m, sid, kind, toks)
            except Exception as e:  # noqa: BLE001 - an effect's gate fails shut
                why = (f"the {kind} check failed ({type(e).__name__}: {e}); run jflow check and "
                       "tell chief.")
            if why:
                return deny(why)
    return 0


def check_effect(m, sid, kind, toks):
    """None when this push or gh pr create may run, else why not."""
    L = H.lib()
    cfg = H.config()
    st = L.load(cfg)
    if st.broken:
        return (f"the jflow ledger has {len(st.broken)} broken line(s); no {kind} until jflow check is "
                "clean (tell chief).")
    t, why = check_attempt(L, st, m, sid, kind)
    if t is None:
        return why
    b = open_effect(st, m, sid, kind)
    if b is None:
        return (f"no open effect of this attempt for {kind}; run jflow effect begin --what {kind} "
                "--ref ... first.")
    if kind == "pr-create":
        return check_pr_target(L, cfg, st, t, b, toks)
    return None


def main():
    g = H.gate(need_marker=False)
    if g is None:
        return 0
    data, c, _ = g
    sid = data.get("session_id")
    ms, m = H.read_state(H.marker_file(c, sid))
    if ms != "ok":
        ps, p = H.read_state(H.pending_file(c, sid))
        if ps == "ok" and p.get("pending") and ms == "missing":
            m = p
        elif ms == "bad" or ps == "bad":
            # this session has a marker we cannot read: refuse only external effects
            return refuse_effects(data, "this session's jflow marker cannot be read")
        else:
            return 0
    tool = data.get("tool_name")
    if tool == "EnterWorktree":
        return deny("worktrees are not used here; work in ./repo with git -C")
    if tool in FILE_TOOLS:
        return check_file(c, m, data)
    if tool == "Bash":
        return check_bash(c, m, data)
    return 0


def refuse_effects(data, why):
    """Refuse git push and gh pr create in this Bash call; pass everything else."""
    if data.get("tool_name") != "Bash":
        return 0
    cmd = (data.get("tool_input") or {}).get("command")
    for seg in (segments(cmd) if isinstance(cmd, str) else None) or []:
        toks = strip_prefix(seg)
        if toks and (is_git_push(toks) or is_gh_pr_create(toks)):
            return deny(f"{why}; no git push or gh pr create until it is fixed (tell chief).")
    return 0


def fallback():
    """Without the helper: refuse git push and gh pr create of a structure session (config
    enabled, a marker or pending marker for this session id); pass everything else."""
    try:
        data = json.loads(sys.stdin.read() or "null")
        if not isinstance(data, dict) or data.get("tool_name") != "Bash":
            return 0
        sid = data.get("session_id")
        if not isinstance(sid, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", sid):
            return 0
        cfgp = os.environ.get("JFLOW_CONFIG") or os.path.expanduser("~/.config/jflow/config.json")
        with open(cfgp, encoding="utf-8") as f:
            c = json.load(f)
        if not isinstance(c, dict) or c.get("enabled") is not True:
            return 0
        root = c.get("data_root")
        if not isinstance(root, str) or not root:
            return 0
        root = os.path.expandvars(os.path.expanduser(root))
        # any marker file of this session id, readable or not, makes it a structure session
        if not any(os.path.lexists(os.path.join(root, "run", d, sid + ".json"))
                   for d in ("sessions", "pending")):
            return 0
        return refuse_effects(data, "the jflow hook helper (jflow_hooklib.py) did not load")
    except Exception:  # noqa: BLE001 - cannot tell the structure: pass
        return 0


if __name__ == "__main__":
    sys.exit(H.run(main, "jflow_guard") if H is not None else fallback())
