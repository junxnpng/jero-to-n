#!/usr/bin/env python3
"""Hook to run before a tool call: refuse an rm or rmdir of a system folder or a home folder.

Refused, without asking, each also as "everything in it" (`/*`, `/usr/*`, `~/.*`):
  - `/` and a top-level folder (`/etc`, `/opt`, `/tmp`, ...);
  - a folder directly in one of these: /System, /Library, /usr, /bin, /sbin, /lib, /lib64, /boot and
    /private (`/usr/lib`);
  - the home folder and any folder above it;
  - a folder directly under /home or /Users.
Capital and small letters count as the same, as on the usual disk of macOS.
A pattern that names some files (`/tmp/job-*`, `~/*.bak`) passes, and so does every other path, also a
folder in /etc, /var or /opt (`/var/lib`).

How the command is read, and what is not seen, is in hook_input.py. These pass too: a path with a value
that the hook cannot know (`"$DIR"/*`), find -delete, a delete through xargs, a script or another
program, and a command that cannot be read (unbalanced quotes). The hook does not replace the tool's
own rules.

Input: the JSON of the call on stdin. A refusal exits 2 with the reason on stderr.
"""
import fnmatch
import os
import re
import sys

import hook_input
from hook_input import UNKNOWN

ANYTHING = re.compile(r"(?=.*[*?\[])(?:[.*?]|\[[^\]]*\])+")  # a name of wildcards and dots only
BRACES = re.compile(r"\{([^{}]*,[^{}]*)\}")
# In small letters, as protected() compares.
HOMES = ("/home", "/users")
# Without the folders in which single files come and go, such as /etc and /dev.
SYSTEM = ("/system", "/library", "/usr", "/bin", "/sbin", "/lib", "/lib64", "/boot", "/private")


def protected(path, home):
    """Why deleting this normalized absolute path is refused, or None."""
    small, home = path.lower(), home.lower()
    parent = os.path.dirname(small)
    if path == "/":
        return "the root folder"
    if parent == "/":
        return f"the top-level folder {path}"
    if small == home or home.startswith(small + "/"):
        return f"the home folder or a folder above it ({path})"
    if any(fnmatch.fnmatchcase(p, parent) for p in HOMES):
        return f"a home folder ({path})"
    if any(fnmatch.fnmatchcase(p, parent) for p in SYSTEM):
        return f"a folder of the system ({path})"
    return None


def braces(word):
    """The words that a{b,c} stands for."""
    words = [word]
    while len(words) < 500:
        i = next((i for i, w in enumerate(words) if BRACES.search(w)), None)
        if i is None:
            break
        w = words[i]
        m = BRACES.search(w)
        words[i:i + 1] = [w[:m.start()] + part + w[m.end():] for part in m.group(1).split(",")]
    return words


def check_target(word, cwd, home):
    if not word or UNKNOWN in word or (UNKNOWN in cwd and not word.startswith("/")):
        return None
    # normpath keeps two slashes at the start.
    path = whole = re.sub("^/+", "/", os.path.normpath(os.path.join(cwd, word)))
    while ANYTHING.fullmatch(os.path.basename(path)):
        path = os.path.dirname(path)
    why = protected(path, home)
    return ("everything in " if path != whole else "") + why if why else None


def targets(words):
    """The paths an rm or rmdir acts on; [] for any other command."""
    if os.path.basename(words[0]) not in ("rm", "rmdir"):
        return []
    out, options = [], True
    for a in words[1:]:
        if options and a == "--":
            options = False
        elif not (options and a.startswith("-") and a != "-"):
            out.append(a)
    return out


def reasons(command, cwd, home):
    out = []
    for words, where in hook_input.calls(command, cwd):
        for target in targets(words):
            for word in braces(target):
                why = check_target(hook_input.tilde(word, home), where, home)
                if why:
                    out.append(f"{words[0]} {word}: {why}")
    return out


def main():
    data = hook_input.load()
    command = hook_input.command(data)
    if not re.search(r"\brm\b|\brmdir\b", command):
        return 0
    home = os.path.normpath(os.environ.get("HOME") or os.path.expanduser("~"))
    try:
        found = reasons(command, hook_input.folder(data), home)
    except hook_input.UNREADABLE:
        return 0
    if found:
        print("Blocked by rm_guard: this deletes a protected folder: " + "; ".join(found)
              + ". Name the specific files or subfolders.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
