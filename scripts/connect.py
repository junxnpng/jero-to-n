#!/usr/bin/env python3
"""Link a coding tool to this repository, keep what was there before, and undo it.

usage: connect.py link [--instructions FILE] [--skills FOLDER] [--replace] [--dry-run]
       connect.py settings FILE... [--dry-run]
       connect.py check [--instructions FILE] [--skills FOLDER]
       connect.py undo BACKUP [--dry-run]

It knows no tool: the paths come from the documentation of the tool.

  link      makes FILE a link to AGENTS.md, and puts a link to every skill of skills/ into FOLDER.
            If something else is in a place it stops and names it. --replace moves that into the
            backup first.
  settings  run it before settings files are edited. Copies them into the backup. A file that is a
            link becomes a file of its own, so that editing it does not change the place it led to.
  check     changes nothing. Exit code 1 when a link is missing or leads elsewhere.
  undo      puts back what the backup holds, and moves what is there now into BACKUP/undone.

Backups are folders in ~/chief/backups (or $CONNECT_BACKUPS), one for each run, readable only by the
user. Files whose name says that they hold a login or a secret are refused.
Exit code: 0 done, 1 refused or a check failed, 2 wrong usage.
"""
import argparse
import datetime
import fnmatch
import json
import os
import shlex
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RECORD = "record.jsonl"
SECRET_NAMES = ("*auth*.json", "*credential*", ".env*", "*.env", "id_*", "*.pem", "*.key", "*token*", "*secret*",
                ".netrc")


class Refused(Exception):
    pass


def clean(path):
    """The absolute path, with links in it left as they are."""
    path = os.path.abspath(os.path.expanduser(path))
    if path in ("/", os.path.abspath(os.path.expanduser("~"))):
        raise Refused(f"{path}: not a place to change")
    return path


def secret(path):
    return any(fnmatch.fnmatch(os.path.basename(path).lower(), pattern) for pattern in SECRET_NAMES)


def check_place(path):
    """Refuse a place whose name says secret, that is reached through a link, or in which nothing can be made."""
    if secret(path) or secret(os.path.realpath(path)):
        raise Refused(f"{path}: the name says that it holds a login or a secret")
    home = os.path.abspath(os.path.expanduser("~"))
    folder = os.path.dirname(path)
    # The top of the file system has links of its own on some systems, such as /tmp.
    while folder != home and os.path.dirname(folder) != "/":
        if os.path.islink(folder):
            raise Refused(f"{folder} is a link to {leads_to(folder)}: what is put there changes that place. "
                          "Move the link away first")
        folder = os.path.dirname(folder)
    folder = os.path.dirname(path)
    while not os.path.lexists(folder):
        folder = os.path.dirname(folder)
    if not os.path.isdir(folder) or not os.access(folder, os.W_OK | os.X_OK):
        raise Refused(f"{folder} is not a folder that can be written")


def leads_to(path):
    """Where a link leads, as an absolute path; None when it is no link."""
    if not os.path.islink(path):
        return None
    return os.path.normpath(os.path.join(os.path.dirname(path), os.readlink(path)))


class Backup:
    """One folder with what was there before, and a line for each change, written before the change."""

    def __init__(self, dry_run):
        self.dry_run, self.folder, self.count = dry_run, None, 0

    def add(self, entry):
        if self.dry_run:
            return None
        if self.folder is None:
            base = Path(os.environ.get("CONNECT_BACKUPS") or os.path.expanduser("~/chief/backups"))
            base.mkdir(parents=True, exist_ok=True)
            stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
            for n in range(1, 100):
                self.folder = base / (f"{stamp}-connect" + (f"-{n}" if n > 1 else ""))
                try:
                    self.folder.mkdir(mode=0o700)
                    break
                except FileExistsError:
                    continue
            else:
                raise Refused(f"{base}: no free name for a backup")
        self.count += 1
        kept = f"{self.count:03d}-{os.path.basename(entry['path'])}"
        with open(self.folder / RECORD, "a", encoding="utf-8") as f:
            f.write(json.dumps({**entry, "kept": kept}, ensure_ascii=False) + "\n")
        return str(self.folder / kept)

    def tell(self):
        if self.folder:
            print(f"backup: {self.folder}")
            print("undo:   " + " ".join(map(shlex.quote, ["python3", str(REPO / "scripts" / "connect.py"), "undo",
                                                          str(self.folder)])))


def skills():
    return sorted(p.parent for p in (REPO / "skills").glob("*/SKILL.md"))


def wanted(args):
    """[(link, where it has to lead)]"""
    out = []
    if args.instructions:
        out.append((clean(args.instructions), str(REPO / "AGENTS.md")))
    if args.skills:
        folder = clean(args.skills)
        out += [(os.path.join(folder, p.name), str(p)) for p in skills()]
    if not out:
        raise Refused("name --instructions, --skills or both")
    return out


def make_folders(path, backup, dry_run, made):
    """made: the folders of this run, which a dry run only names."""
    missing = []
    while not os.path.lexists(path) and path not in made:
        missing.append(path)
        path = os.path.dirname(path)
    for folder in reversed(missing):
        print(f"make    {folder}")
        made.add(folder)
        backup.add({"path": folder, "was": "nothing", "now": "folder"})
        if not dry_run:
            os.mkdir(folder)


def link(args):
    todo, in_the_way, made = [], [], set()
    for path, target in wanted(args):
        check_place(path)
        if (os.path.realpath(os.path.dirname(path)) + os.sep).startswith(str(REPO) + os.sep):
            raise Refused(f"{path} is in this repository: a link there would replace what it leads to")
        if os.path.isdir(path) and not os.path.islink(path):
            if target.endswith("AGENTS.md"):
                raise Refused(f"{path} is a folder: --instructions takes a file")
            for folder, folders, files in os.walk(path):
                for name in folders + files:
                    if secret(name):
                        raise Refused(f"{os.path.join(folder, name)}: the name says that it holds a login or a secret")
        if leads_to(path) == target:
            print(f"ok      {path}")
            continue
        if os.path.lexists(path):
            in_the_way.append(path)
        todo.append((path, target))
    if in_the_way and not args.replace:
        for path in in_the_way:
            to = leads_to(path)
            print(f"there   {path}" + (f" -> {to}" if to else ""), file=sys.stderr)
        raise Refused("these places are taken; --replace moves what is there into the backup. Nothing was changed")
    backup = Backup(args.dry_run)
    try:
        for path, target in todo:
            make_folders(os.path.dirname(path), backup, args.dry_run, made)
            there = os.path.lexists(path)
            kept = backup.add({"path": path, "was": "moved" if there else "nothing", "now": target})
            if there:
                print(f"keep    {path}")
                if not args.dry_run:
                    shutil.move(path, kept)
            print(f"link    {path} -> {target}")
            if not args.dry_run:
                os.symlink(target, path)
    finally:
        backup.tell()
    return 0


def settings(args):
    paths = [clean(p) for p in args.files]
    for path in paths:
        check_place(path)
        if os.path.lexists(path) and not os.path.isfile(path):
            raise Refused(f"{path} is not a file, or a link that leads nowhere")
        if os.path.lexists(path) and not os.access(path, os.R_OK):
            raise Refused(f"{path} cannot be read")
        if not os.path.isdir(os.path.dirname(path)):
            raise Refused(f"{os.path.dirname(path)}: no such folder")
        if os.path.islink(path) and os.path.lexists(path + ".new"):
            raise Refused(f"{path}.new is in the way; a run that broke off can have left it")
    backup = Backup(args.dry_run)
    try:
        for path in paths:
            if os.path.islink(path):
                print(f"keep    {path} -> {leads_to(path)}, and make it a file of its own")
                kept = backup.add({"path": path, "was": "moved", "now": "file"})
                if not args.dry_run:
                    new = path + ".new"
                    shutil.copy2(path, new)
                    os.symlink(os.readlink(path), kept)
                    os.replace(new, path)  # in one step: there is a settings file at every moment
            elif os.path.exists(path):
                print(f"copy    {path}")
                kept = backup.add({"path": path, "was": "copied", "now": "file"})
                if not args.dry_run:
                    shutil.copy2(path, kept)
            else:
                print(f"new     {path}: undo will take it away")
                backup.add({"path": path, "was": "nothing", "now": "file"})
    finally:
        backup.tell()
    return 0


def check(args):
    bad = 0
    for path, target in wanted(args):
        to = leads_to(path)
        if to == target and os.path.exists(path):
            print(f"ok      {path}")
            continue
        bad += 1
        if not os.path.lexists(path):
            print(f"missing {path}")
        else:
            print(f"other   {path}" + (f" -> {to}" if to else ": not a link"))
    if args.skills:
        folder = clean(args.skills)
        known = {p.name for p in skills()}
        for name in sorted(os.listdir(folder) if os.path.isdir(folder) else []):
            to = leads_to(os.path.join(folder, name)) or ""
            if name not in known and to.startswith(str(REPO) + os.sep):
                bad += 1
                print(f"old     {os.path.join(folder, name)} -> {to}: no such skill any more")
    return 1 if bad else 0


def undo(args):
    folder = Path(clean(args.backup))
    record = folder / RECORD
    if not record.is_file():
        raise Refused(f"{record}: no such file; undone already, or not a backup of connect.py")
    try:
        entries = [json.loads(line) for line in record.read_text(encoding="utf-8").splitlines()]
    except ValueError as e:
        raise Refused(f"{record}: a line is not JSON ({e}). Nothing was changed") from e
    undone = folder / "undone"
    gone = set()  # what this undo takes out; in a dry run it is still there
    for e in reversed(entries):
        path, kept = e["path"], str(folder / e["kept"])
        if e["now"] == "folder":
            if os.path.isdir(path) and all(os.path.join(path, name) in gone for name in os.listdir(path)):
                print(f"remove  {path}")
                gone.add(path)
                if not args.dry_run:
                    os.rmdir(path)
            elif os.path.isdir(path):
                print(f"stays   {path}: something else is in it")
            continue
        if e["was"] != "nothing" and not os.path.lexists(kept):
            print(f"stays   {path}: it was not changed")
            continue
        if os.path.lexists(path):
            print(f"aside   {path}")
            if e["was"] == "nothing":
                gone.add(path)
            if not args.dry_run:
                undone.mkdir(exist_ok=True)
                shutil.move(path, str(undone / e["kept"]))
        if e["was"] != "nothing":
            print(f"restore {path}")
            if not args.dry_run:
                shutil.move(kept, path)
    if not args.dry_run:
        record.rename(folder / ("undone-" + RECORD))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="action", required=True)
    for name, run in (("link", link), ("settings", settings), ("check", check), ("undo", undo)):
        p = sub.add_parser(name)
        p.set_defaults(run=run)
        if name in ("link", "check"):
            p.add_argument("--instructions")
            p.add_argument("--skills")
        if name == "link":
            p.add_argument("--replace", action="store_true")
        if name == "settings":
            p.add_argument("files", nargs="+")
        if name == "undo":
            p.add_argument("backup")
        if name != "check":
            p.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        return args.run(args)
    except (Refused, OSError) as e:
        print(f"connect: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
