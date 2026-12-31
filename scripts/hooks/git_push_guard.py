#!/usr/bin/env python3
"""Hook to run before a tool call: refuse the pushes that only the user may do.

Refused, in any repository:
  - deleting a remote branch or tag: --delete, -d, or a refspec with an empty source (`:x`,
    `+:refs/heads/x`);
  - a force push (--force, -f, --force-with-lease, `+x`) to main or master, also when no branch is
    named and main or master is checked out.
Every `git push` in the command is checked; how the command is read, and what is not seen, is in
hook_input.py. The bare `:` / `+:` (push matching branches) is not a deletion.
These pass too: --prune, --mirror, --all, a pattern of branches, that a branch belongs to somebody
else, a base branch with another name, a branch whose name the hook cannot know (a variable that the
command does not set, `$(...)`), a push by a script, and a command that cannot be read (unbalanced
quotes).

Input: the JSON of the call on stdin. A refusal exits 2 with the reason on stderr.
"""
import os
import re
import subprocess
import sys

import hook_input

PUSH_OPTS_WITH_VALUE = {"-o", "--push-option", "--receive-pack", "--exec", "--repo"}
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
BASES = {"main", "master"}


def push_args(words, cwd):
    """(folder, arguments) of `git ... push ...`, or None if the command is not a git push."""
    if os.path.basename(words[0]) != "git":
        return None
    i = 1
    while i < len(words) and words[i].startswith("-"):
        if words[i] == "-C" and i + 1 < len(words):
            cwd = os.path.join(cwd, words[i + 1])
        i += 2 if words[i] in GIT_OPTS_WITH_VALUE else 1
    if i >= len(words) or words[i] != "push":
        return None
    return cwd, words[i + 1:]


def read_args(args):
    """(options, refspecs): short options one by one, without the values of options and the remote."""
    options, names, repo, i = set(), [], False, 0
    while i < len(args):
        a = args[i]
        if a == "--":
            names += args[i + 1:]
            break
        if a in PUSH_OPTS_WITH_VALUE:
            repo = repo or a == "--repo"
            i += 1
        elif a.startswith("--"):
            repo = repo or a.startswith("--repo=")
            options.add(a.split("=")[0])
        elif a.startswith("-"):
            if not a.startswith("-o"):
                options.update("-" + c for c in a[1:])
        else:
            names.append(a)
        i += 1
    return options, names if repo else names[1:]


def current_branch(cwd):
    try:
        run = subprocess.run(["git", "-C", cwd, "symbolic-ref", "--short", "HEAD"], timeout=5,
                             stdin=subprocess.DEVNULL, capture_output=True, text=True)
    except (OSError, ValueError, subprocess.SubprocessError):
        return ""
    return run.stdout.strip()


def reasons(command, cwd):
    """Why the pushes in the command are refused; empty when they are not."""
    out = []
    for words, folder in hook_input.calls(command, cwd):
        push = push_args(words, folder)
        if push is None:
            continue
        where, args = push
        options, refspecs = read_args(args)
        for option in sorted(options & {"--delete", "-d"}):
            out.append(f"{option} deletes remote branches")
        for spec in refspecs:
            bare = spec.lstrip("+")
            if bare.startswith(":") and len(bare) > 1:
                out.append(f"refspec {spec} deletes a remote branch or tag (empty source before ':')")
        force = bool(options & {"--force", "-f", "--force-with-lease"})
        for spec in refspecs or (["HEAD"] if force else []):
            if not (force or spec.startswith("+")):
                continue
            target = spec.lstrip("+").split(":")[-1]
            if target in ("HEAD", "@"):
                target = current_branch(where)
            target = re.sub("^(refs/)?heads/", "", target)
            if target in BASES:
                out.append(f"a force push to {target}")
    return out


def main():
    data = hook_input.load()
    command = hook_input.command(data)
    if "push" not in command:
        return 0
    try:
        found = reasons(command, hook_input.folder(data))
    except hook_input.UNREADABLE:
        return 0
    if not found:
        return 0
    print(f"Blocked by git_push_guard: {'; '.join(found)}. Only the user does this: go on without "
          "it and tell the user.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
