#!/usr/bin/env python3
"""List the folders under jun-harness/ that belong to this repo only (harness-local.list).

Usage: localdirs.py [--repo DIR]
Prints one folder name per line. tools/merge.py does not build these folders into dist/ and
sync-from-vault.sh does not mirror them, so both read the same list through this file.
A missing list means no such folder. A line that is not a plain folder name, a name the
build uses (claude, codex, docs) or a name listed twice is an error: nothing is guessed.
Exit codes: 0 ok, 1 error.
"""
import argparse
import re
import sys
from pathlib import Path

LIST_NAME = "harness-local.list"
BASE = "jun-harness"
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
BUILT = ("claude", "codex", "docs")


class LocalDirsError(Exception):
    pass


def read(repo):
    """Names of the local-only folders under jun-harness/, in list order."""
    path = Path(repo) / LIST_NAME
    if not path.exists() and not path.is_symlink():
        return []
    if path.is_symlink() or not path.is_file():
        raise LocalDirsError(f"{LIST_NAME} is not a plain file")
    names = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        name = line.split("#", 1)[0].strip()
        if not name:
            continue
        if not NAME_RE.match(name):
            raise LocalDirsError(f"{LIST_NAME}:{n}: {name!r} is not a folder name "
                                 "(lowercase, digits, '-')")
        if name in BUILT:
            raise LocalDirsError(f"{LIST_NAME}:{n}: {name} is a folder the build reads")
        if name in names:
            raise LocalDirsError(f"{LIST_NAME}:{n}: {name} is listed twice")
        names.append(name)
    return names


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    try:
        names = read(args.repo)
    except LocalDirsError as e:
        sys.stderr.write(f"localdirs: {e}\n")
        return 1
    for name in names:
        print(name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
