#!/usr/bin/env python3
"""Print a snapshot of folders, so that two runs can be compared for "unchanged".

Usage: snapshot.py DIR...
One line per path (the folder itself included): path, inode, mtime_ns, mode, and the
sha256 of a file, "l:<target>" of a symlink or "d" of a folder. Symlinks are not followed.
.git/ folders are left out (git refreshes its index on reads); compare git state with
git rev-parse HEAD and git status --porcelain instead. A missing DIR prints "<DIR> missing".
"""
import hashlib
import os
import sys


def line(p):
    st = os.lstat(p)
    if os.path.islink(p):
        what = "l:" + os.readlink(p)
    elif os.path.isdir(p):
        what = "d"
    else:
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 16), b""):
                h.update(chunk)
        what = h.hexdigest()
    return f"{p}\t{st.st_ino}\t{st.st_mtime_ns}\t{oct(st.st_mode)}\t{what}"


def snapshot(root):
    if not os.path.lexists(root):
        return [f"{root} missing"]
    out = [line(root)]
    if os.path.islink(root) or not os.path.isdir(root):
        return out
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d != ".git")
        for n in sorted(dns) + sorted(fns):
            out.append(line(os.path.join(dp, n)))
    return out


def main(argv):
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    for root in argv:
        for x in snapshot(root):
            print(x)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
