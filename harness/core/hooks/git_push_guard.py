#!/usr/bin/env python3
"""PreToolUse hook (matcher Bash): block remote branch deletion through a colon refspec.

Input: the hook JSON on stdin ({"tool_name", "tool_input": {"command"}, "cwd", ...}).
Every `git push` in the command (after `;`, `&&`, `|`, env/VAR= prefixes, `git -C/-c`
options, redirections) is checked in any repo. A refspec whose source part is empty
(`:x`, `+:x`, `:refs/heads/x`) deletes the remote ref; it exits 2 with a short message on
stderr, which Claude shows to the model. The bare `:` / `+:` (push matching branches) is
not a deletion and passes. `--delete`/`-d` are left to the deny list in settings.json.
A command that cannot be parsed (unbalanced quotes) is let through.
"""
import json
import os
import re
import shlex
import sys

SEPARATORS = {";", "&&", "||", "|", "&", "|&", "(", ")"}
PUSH_OPTS_WITH_VALUE = {"-o", "--push-option", "--receive-pack", "--exec", "--repo"}
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
WRAPPERS = {"env", "command", "time", "nohup"}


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
    """Drop leading VAR=value words and env/command wrappers."""
    i = 0
    while i < len(tokens) and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[i])
                               or tokens[i] in WRAPPERS):
        i += 1
    return tokens[i:]


def push_args(tokens):
    """Return the arguments of `git ... push ...`, or None if the line is not a git push."""
    if not tokens or os.path.basename(tokens[0]) != "git":
        return None
    i = 1
    while i < len(tokens) and tokens[i].startswith("-"):
        i += 2 if tokens[i] in GIT_OPTS_WITH_VALUE else 1
    if i >= len(tokens) or tokens[i] != "push":
        return None
    return tokens[i + 1:]


def refspecs(args):
    """The refspec arguments of a git push (the remote, given or by --repo, is not one)."""
    pos, repo_opt, i = [], False, 0
    while i < len(args):
        a = args[i]
        if a == "--":
            pos += args[i + 1:]
            break
        if a in PUSH_OPTS_WITH_VALUE:
            repo_opt = repo_opt or a == "--repo"
            i += 2
            continue
        if a.startswith("--repo="):
            repo_opt = True
        elif not a.startswith("-"):
            pos.append(a)
        i += 1
    return pos if repo_opt else pos[1:]


def deletions(command):
    """Refspecs in the command that delete a remote ref (empty source part)."""
    segs = segments(command)
    if segs is None:
        return []
    out = []
    for seg in segs:
        args = push_args(strip_prefix(seg))
        if args is None:
            continue
        for spec in refspecs(args):
            bare = spec.lstrip("+")
            if bare.startswith(":") and len(bare) > 1:
                out.append(spec)
    return out


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    command = (data.get("tool_input") or {}).get("command") or ""
    if data.get("tool_name") != "Bash" or "push" not in command or ":" not in command:
        return 0
    specs = deletions(command)
    if not specs:
        return 0
    print(f"Blocked by git_push_guard: refspec {', '.join(specs)} deletes a remote branch "
          "(empty source before ':'). Remote branch deletion is the user's call: ask the user, "
          "or let them delete it in the GitHub UI.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
