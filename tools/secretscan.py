#!/usr/bin/env python3
"""Scan files for secrets with the shapes of harness/core/hooks/secret_guard.py.

Usage: secretscan.py PATH...    files, or folders walked (.git, __pycache__, .DS_Store, *.pyc
                                skipped; symlinks are not followed)
Prints "secret: <path>: <kinds>" per hit; the matched text is never printed.
Exit codes: 0 none found, 1 found (or the guard is missing), 2 usage.
"""
import importlib.util
import os
import sys
from pathlib import Path

GUARD = Path(__file__).resolve().parent.parent / "harness" / "core" / "hooks" / "secret_guard.py"
SKIP_DIRS = {".git", "__pycache__"}


class ScanError(Exception):
    pass


def _guard():
    if not GUARD.is_file():
        raise ScanError(f"{GUARD} is missing; cannot check for secrets")
    spec = importlib.util.spec_from_file_location("secret_guard", GUARD)
    mod = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(mod)
    return mod


def iter_files(roots):
    for root in roots:
        root = str(root)
        if os.path.islink(root):
            continue
        if os.path.isfile(root):
            yield root
            continue
        for dp, dns, fns in os.walk(root):
            dns[:] = sorted(d for d in dns if d not in SKIP_DIRS and not os.path.islink(os.path.join(dp, d)))
            for n in sorted(fns):
                p = os.path.join(dp, n)
                if n == ".DS_Store" or n.endswith(".pyc") or os.path.islink(p):
                    continue
                yield p


def scan(roots, environ=None):
    """Return [(path, [kinds])] for every file with a hit."""
    guard = _guard()
    env = os.environ if environ is None else environ
    hits = []
    for p in iter_files(roots):
        with open(p, encoding="utf-8", errors="ignore") as f:
            kinds = guard.findings(f.read(), env)
        if kinds:
            hits.append((p, kinds))
    return hits


def main(argv):
    if not argv or any(a.startswith("-") for a in argv):
        print(__doc__, file=sys.stderr)
        return 2
    try:
        hits = scan(argv)
    except ScanError as e:
        print(f"secretscan: {e}", file=sys.stderr)
        return 1
    for p, kinds in hits:
        print(f"secret: {p}: {', '.join(kinds)}")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
