#!/usr/bin/env python3
"""Tree hash of a feature folder, and the outbox list (C/outbox.list) for A to write.

Usage: treehash.py tree DIR                    print the tree hash of a folder (no git: every
                                                file but .DS_Store, __pycache__/, *.pyc)
       treehash.py tree --repo REPO FEATURE    the same over the files git would commit
       treehash.py --list --root ROOT [--base F=HASH]... [--delete F=HASH]... F...
                                                print an outbox.list for the feature folders
                                                ROOT/F (base "none" unless given)
Tree hash: sha256 over the lines "<sha256 of file>  <path in the feature>\\n", the lines
sorted bytewise. The exec bit is not hashed. A symlink inside the folder is an error.
Exit codes: 0 ok, 1 error, 2 usage.
"""
import argparse
import hashlib
import os
import sys
from pathlib import Path

import features
import outbox


class TreeError(Exception):
    pass


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def walk_files(folder):
    """Sorted folder-relative paths of every file under folder, junk left out; no symlinks."""
    folder = Path(folder)
    out = []
    for dp, dns, fns in os.walk(folder):
        for n in list(dns):
            if os.path.islink(os.path.join(dp, n)):
                raise TreeError(f"{os.path.join(dp, n)}: symlink; not allowed in a feature")
        dns[:] = sorted(d for d in dns if d not in features.JUNK_DIRS)
        for n in fns:
            p = os.path.join(dp, n)
            rel = Path(p).relative_to(folder).as_posix()
            if features.is_junk(rel):
                continue
            if os.path.islink(p):
                raise TreeError(f"{p}: symlink; not allowed in a feature")
            out.append(rel)
    return sorted(out)


def file_lines(folder, rels):
    out = []
    for rel in rels:
        p = Path(folder) / rel
        if p.is_symlink() or not p.is_file():
            raise TreeError(f"{p}: not a plain file")
        out.append(f"{sha_file(p)}  {rel}")
    return out


def tree_of_lines(lines):
    data = b"".join(sorted(line.encode("utf-8") + b"\n" for line in lines))
    return hashlib.sha256(data).hexdigest()


def tree_of_folder(folder):
    return tree_of_lines(file_lines(folder, walk_files(folder)))


def tree_of_feature(repo, name):
    """Tree of repo/name over the files git would commit.

    None when there is no folder, or when the folder holds no source files (only ignored
    leftovers such as __pycache__ or .venv): such a folder counts as absent.
    """
    folder = Path(repo) / name
    if not folder.exists() and not folder.is_symlink():
        return None
    if folder.is_symlink() or not folder.is_dir():
        raise TreeError(f"{folder}: not a folder")
    files = features.source_files(repo, name)
    if not files:
        return None
    return tree_of_lines(file_lines(folder, files))


def main(argv):
    if len(argv) >= 2 and argv[0] == "tree":
        ap = argparse.ArgumentParser(prog="treehash.py tree")
        ap.add_argument("--repo")
        ap.add_argument("target")
        a = ap.parse_args(argv[1:])
        try:
            h = tree_of_feature(a.repo, a.target) if a.repo else tree_of_folder(a.target)
        except (TreeError, features.FeatureError, OSError) as e:
            print(f"treehash: {e}", file=sys.stderr)
            return 1
        if h is None:
            print(f"treehash: {a.target}: no such folder", file=sys.stderr)
            return 1
        print(h)
        return 0
    if argv[:1] == ["--list"]:
        ap = argparse.ArgumentParser(prog="treehash.py --list")
        ap.add_argument("--root", required=True)
        ap.add_argument("--base", action="append", default=[])
        ap.add_argument("--delete", action="append", default=[])
        ap.add_argument("features", nargs="*")
        a = ap.parse_args(argv[1:])
        try:
            bases = dict(x.split("=", 1) for x in a.base)
            deletes = [tuple(x.split("=", 1)) for x in a.delete]
            feats = []
            for f in a.features:
                features.check_name(f)
                folder = Path(a.root) / f
                lines = file_lines(folder, walk_files(folder))
                feats.append((f, bases.get(f), [tuple(line.split("  ", 1)) for line in lines]))
            sys.stdout.write(outbox.render(feats, deletes))
        except (TreeError, features.FeatureError, outbox.OutboxError, ValueError, OSError) as e:
            print(f"treehash: {e}", file=sys.stderr)
            return 1
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
