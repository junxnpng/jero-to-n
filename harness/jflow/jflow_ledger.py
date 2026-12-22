"""jflow say and jflow check: the one way to write a ledger line, and the check of a whole ledger.

  jflow say [--ledger FILE --job JOB] [--by WHO] KIND [key=value | key:=json ...]
      Append one line after checking it against ledger-kinds.json (beside this file): the kind is
      known, WHO may write it, it has its fields and their values are allowed. key=value is text;
      key:=json is a number, true/false, a list or an object. Without --ledger and --job the job is
      the one of the current folder (its marker). WHO is $JFLOW_ROLE, which jflow session sets for
      every session; --by may not differ from it. A work review (`review.done` of `work-review`)
      is refused while repo/ has uncommitted changes or another HEAD than the commit it names.
  jflow check [--ledger FILE]
      Read every line and list the ones that break the table, by line number. Exit 1 when any does.

Called by jflow.py, which hands over itself as `j`.
"""
import json
import os
import re
import sys

KINDS = os.path.join(os.path.dirname(os.path.realpath(__file__)), "ledger-kinds.json")
COMMON = ("t", "by", "job", "kind")
TYPES = {"int": int, "list": list, "bool": bool, "text": str}


def table():
    with open(KINDS, encoding="utf-8") as handle:
        return json.load(handle)["kinds"]


def problems(line, kinds, say=False):
    """What is wrong with one line, as short sentences (empty: nothing)."""
    lacking = [key for key in COMMON if key not in line and not (say and key == "t")]
    if lacking:
        return [f"lacks {', '.join(lacking)}"]
    if not all(isinstance(line[key], str) for key in COMMON if key in line):
        return ["t, by, job and kind must be text"]
    kind = kinds.get(line["kind"])
    if kind is None:
        return [f"unknown kind {line['kind']}"]
    found = []
    if line["by"] not in kind["by"]:
        found.append(f"{line['by']} may not write {line['kind']} (only {', '.join(kind['by'])})")
    if say and kind.get("say") is False:
        found.append(f"{line['kind']} is written only by the jflow script (submit, export)")
    missing = [key for key in kind["fields"] if key not in line]
    if missing:
        found.append(f"{line['kind']} lacks {', '.join(missing)}")
    for key, name in kind.get("types", {}).items():
        value = line.get(key)
        if (value is not None or key in kind["fields"]) and key in line and (not isinstance(value, TYPES[name]) or name == "int" and isinstance(value, bool)):
            found.append(f"{key} must be {name}, not {value!r} (key:=... gives a JSON value)")
    allowed = dict(kind.get("values", {}), **(kind.get("say_values", {}) if say else {}))
    for key, values in allowed.items():
        if key in line and (not isinstance(line[key], str) or line[key] not in values):
            found.append(f"{key} {line[key]!r} is not one of {', '.join(values)}")
    return found


def parse(pairs):
    fields = {}
    for pair in pairs:
        match = re.match(r"([a-z_][a-z0-9_]*)(:?=)(.*)$", pair, re.S)
        if not match:
            raise ValueError(f"{pair!r} is not key=value or key:=json")
        key, sign, value = match.groups()
        if key in COMMON:
            raise ValueError(f"the field {key} is set by jflow say, not by key=value")
        if sign == ":=":
            try:
                value = json.loads(value)
            except ValueError:
                raise ValueError(f"{key}: {value!r} is not JSON (use {key}=... for text)") from None
        fields[key] = value
    return fields


def here(j):
    """(marker, repo folder or None) of the job the current folder belongs to, or None."""
    for folder in (os.getcwd(), os.path.join(os.getcwd(), "repo")):
        found = j.load_marker(folder)
        if found:
            return found[1], found[0]
    try:
        with open(j.MARKER, encoding="utf-8") as handle:
            return json.load(handle), None
    except (OSError, ValueError):
        return None


def review_left_repo(j, repo, commit):
    """Why a work review may not be recorded: repo/ changed or moved. None when it is as it was."""
    if not repo or not os.path.isdir(os.path.join(repo, ".git")):
        return None
    if not commit:
        return "a work review names the commit it reviewed (commit=<sha>)"
    if not commit.startswith("sha256:"):
        head = j.git(repo, "rev-parse", "HEAD", check=False) or ""
        if len(commit) < 7 or not head.startswith(commit):
            return f"HEAD of repo/ is {head[:12] or 'unknown'}, not the reviewed commit {commit[:12]}: " \
                   "a review never checks out or commits"
    if j.git(repo, "status", "--porcelain", "--untracked-files=no", check=False):
        return "there are changes in repo/: a review never edits it (undo them, then record the review)"
    return None


def write(j, ledger, job, by, kind, fields, repo=None):
    """Check and append one line; return the problems (nothing appended when there are any)."""
    line = {"by": by, "job": job, "kind": kind, **fields}
    found = problems(line, table(), say=True)
    if not found and kind == "review.done" and fields.get("step") == "work-review":
        why = review_left_repo(j, repo, fields.get("commit"))
        found = [why] if why else []
        commit = fields.get("commit") or ""
        if not found and repo and not commit.startswith("sha256:"):  # the receipts match the full sha
            fields = dict(fields, commit=j.git(repo, "rev-parse", "HEAD", check=False) or commit)
    if not found:
        j.append(ledger, by, job, kind, **fields)
    return found


def say(args, j):
    role = os.environ.get("JFLOW_ROLE")
    if args.by and role and args.by != role:
        j.die(f"--by {args.by} differs from JFLOW_ROLE={role} of this session")
    by = args.by or role
    if not by:
        j.die("give --by (chief, user, plan, test, work or review)")
    try:
        fields = parse(args.pairs)
    except ValueError as e:
        j.die(str(e))
    repo = None
    if args.ledger and args.job:
        ledger, job = os.path.abspath(os.path.expanduser(args.ledger)), args.job
        added = j.last([x for x in j.read_ledger(ledger)[0] if x["job"] == job], "job.added") or {}
        repo = os.path.join(added["folder"], "repo") if added.get("folder") else None
    elif args.ledger or args.job:
        j.die("give both --ledger and --job, or neither (then the job of this folder)")
    else:
        found = here(j)
        if not found:
            j.die("no jflow job here (run it in the job folder, or give --ledger and --job)")
        (marker, repo), ledger, job = found, found[0]["ledger"], found[0]["job"]
    found = write(j, ledger, job, by, args.kind, fields, repo)
    if found:
        j.die("line not written: " + "; ".join(found))
    return 0


def check(args, j):
    path = os.path.abspath(os.path.expanduser(args.ledger or "ledger.jsonl"))
    kinds, bad, count = table(), 0, 0
    try:
        handle = open(path, encoding="utf-8")
    except OSError as e:
        j.die(f"cannot read {path}: {e}")
    with handle:
        for number, raw in enumerate(handle, 1):
            if not raw.strip():
                continue
            count += 1
            try:
                line = json.loads(raw)
                found = problems(line, kinds) if isinstance(line, dict) else ["not a JSON object"]
            except ValueError:
                found = ["not JSON"]
            for problem in found:
                print(f"line {number}: {problem}")
            bad += bool(found)
    if bad:
        print(f"{count} lines, {bad} with problems")
        return 1
    print(f"{count} lines, no problem")
    return 0


def register(commands, run):
    p = commands.add_parser("say", help="append one checked ledger line")
    p.add_argument("--ledger")
    p.add_argument("--job")
    p.add_argument("--by")
    p.add_argument("kind")
    p.add_argument("pairs", nargs="*")
    p.set_defaults(run=run)
    p = commands.add_parser("check", help="check every line of a ledger")
    p.add_argument("--ledger")
    p.set_defaults(run=run)


if __name__ == "__main__":
    sys.exit("run it through jflow.py")
