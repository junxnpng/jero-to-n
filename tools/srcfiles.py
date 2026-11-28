#!/usr/bin/env python3
"""List the source files that leave the working tree: what git would commit.

Usage: srcfiles.py [--repo DIR] [-0] <dir or file> [...]
Prints repo-relative paths (one per line, or NUL-separated with -0) of every file and
symlink under the given folders (or named directly) that is tracked or untracked-but-not-
ignored. Ignored files (.venv, caches, build output, binaries outside tests/fixtures) never
appear, so merge.py, the forbidden-word check and the vault sync all see the same list.
Outside a git work tree it falls back to walking the folders and skipping IGNORE_PARTS and
IGNORE_GLOBS (a file named directly is listed unless those rules skip it).
A nested repository or submodule (a folder git reports as one entry) is an error.
Exit codes: 0 ok, 1 error.
"""
import argparse
import fnmatch
import os
import subprocess
import sys
from pathlib import Path

# Fallback only (no git): names never treated as sources.
IGNORE_PARTS = {".git", ".venv", "node_modules", "__pycache__", ".pytest_cache", "out"}
IGNORE_GLOBS = ("*.pyc", "*.log")
# Never a source, with or without git: Finder metadata (macOS writes it into any folder).
NEVER_SOURCES = {".DS_Store"}


class SourceError(Exception):
    pass


def git_toplevel(repo):
    try:
        r = subprocess.run(["git", "-C", str(repo), "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True, check=False)
    except FileNotFoundError:
        return None
    if r.returncode != 0:
        return None
    return Path(r.stdout.strip()).resolve()


def _ignored(rel):
    """Fallback rule for one repo-relative path, as _walk applies it on the way down."""
    n = rel.name
    return (n in NEVER_SOURCES or any(part in IGNORE_PARTS for part in rel.parts)
            or any(fnmatch.fnmatch(n, g) for g in IGNORE_GLOBS))


def _walk(repo, d):
    out = []
    for dp, dns, fns in os.walk(repo / d):
        links = [n for n in dns if os.path.islink(os.path.join(dp, n))]
        dns[:] = sorted(n for n in dns if n not in IGNORE_PARTS and n not in links)
        for n in fns + links:
            if (n in IGNORE_PARTS or n in NEVER_SOURCES
                    or any(fnmatch.fnmatch(n, g) for g in IGNORE_GLOBS)):
                continue
            out.append((Path(dp) / n).relative_to(repo).as_posix())
    return out


def list_files(repo, dirs):
    """Sorted repo-relative paths of source files (and symlinks) under dirs."""
    repo = Path(repo).resolve()
    top = git_toplevel(repo)
    if top != repo:
        out = []
        for d in dirs:
            p = repo / d
            if p.is_dir():
                out += _walk(repo, d)
            elif os.path.lexists(p) and not _ignored(Path(d)):  # a file named directly
                out.append(Path(d).as_posix())
        return sorted(out)
    r = subprocess.run(
        ["git", "-C", str(repo), "ls-files", "-z", "--cached", "--others", "--exclude-standard",
         "--deduplicate", "--", *dirs],
        capture_output=True, check=False)
    if r.returncode != 0:
        raise SourceError(r.stderr.decode(errors="replace").strip())
    out = []
    for raw in r.stdout.split(b"\0"):
        if not raw:
            continue
        rel = raw.decode("utf-8", errors="surrogateescape")
        p = repo / rel.rstrip("/")
        if rel.endswith("/") or (p.is_dir() and not p.is_symlink()):
            raise SourceError(f"{rel.rstrip('/')}: nested repository or submodule; not supported")
        if not os.path.lexists(p):
            continue  # deleted in the working tree, not yet committed
        if p.name in NEVER_SOURCES:
            continue
        out.append(rel)
    return sorted(set(out))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("-0", dest="nul", action="store_true", help="NUL-separated output")
    ap.add_argument("dirs", nargs="+")
    a = ap.parse_args(argv)
    try:
        files = list_files(a.repo, a.dirs)
    except SourceError as e:
        print(f"srcfiles: {e}", file=sys.stderr)
        return 1
    sep = "\0" if a.nul else "\n"
    sys.stdout.write("".join(f + sep for f in files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
