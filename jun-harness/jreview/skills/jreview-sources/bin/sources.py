#!/usr/bin/env python3
"""Check, record and parse the built-in reviewers of a jreview run folder.

Usage:
    sources.py check <run folder>
    sources.py add <run folder> <code-review | security-review> <reply file>
    sources.py not-run <run folder> <code-review | security-review> <reason...>

Run from the repository under review. Each mode writes `<run>/sources-status.txt`, one line
per reviewer (`<name>: ok, ...` or `<name>: not run: <reason>`), in the order code-review,
security-review; a mode replaces only its reviewer's line.

check: the run folder must hold packet/meta.txt (merge base:, head:) and no report.md (not
verified yet). Prints `merge base: <sha>`, `head: <sha>`, then per reviewer `<name>: ready`
or `<name>: not run: <reason>`, and starts sources-status.txt with the not-run lines only.
Both reviewers read the checked-out files, so both need HEAD at the run's head.
security-review takes no arguments and diffs `origin/HEAD...` (the merge base of origin/HEAD
and HEAD), so it also needs origin/HEAD whose merge base with HEAD is the run's merge base.

add: turns the reviewer's reply into candidates appended to candidates.json (made as [] when
missing), ids going on from the highest `C<n>`, each row exactly `candidate`, `source`,
`path`, `line`, `order_severity`, `claim`, `evidence`, `outcome: null`. code-review lines
`path:line — severity — text` (or a JSON list of {file, line, summary, severity}; a path
with a leading `/`, as code-review writes it, or inside the repository is made relative):
important -> medium, nit -> low, pre_existing -> not added (counted), other or none ->
medium. security-review blocks `# Vuln <n>: <title>: \\`path:line\\`` with `* Severity:`
High / Medium / Low -> high / medium / low (other: medium). Refuses (exit 1, the reviewer
marked not run) an empty reply, or a reviewer already in candidates.json. Prints the status
line, then one line per new candidate: `<id> <path>:<line> <claim>`.

not-run: writes `<name>: not run: <reason>` and prints it.

Exit 0 done, 1 refused (one line saying why), 2 usage error.

Python 3.9, standard library only.
"""
import json
import os
import re
import subprocess
import sys

NAMES = ("code-review", "security-review")
STATUS = "sources-status.txt"
CODE_SEVERITY = {"important": "medium", "nit": "low"}
SECURITY_SEVERITY = {"high": "high", "medium": "medium", "low": "low"}
DASH = r"(?:—|–|--|-)"
# `path:line — severity — text`, maybe as a list item, with the path in backticks.
CODE_LINE = re.compile(r"^\s*(?:[-*]\s+|\d+[.)]\s+)?`?([^\s`:][^`:]*?):(\d+)(?:-\d+)?`?\s+"
                       + DASH + r"\s+`?([A-Za-z_-]+)`?\s+" + DASH + r"\s+(.+?)\s*$")
VULN = re.compile(r"^#+\s*Vuln\s+\d+\s*:\s*(.*?)\s*:?\s*`([^`:]+):(\d+)(?:-\d+)?`\s*$", re.I)
BULLET = re.compile(r"^\s*[-*]\s+\**([A-Za-z ]+?)\**\s*:\s*\**\s*(.*)$")


class Refused(Exception):
    pass


def git(*args):
    proc = subprocess.run(["git"] + list(args), stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, universal_newlines=True)
    return proc.returncode, proc.stdout.strip()


def read_meta(run):
    values = {}
    try:
        with open(os.path.join(run, "packet", "meta.txt"), encoding="utf-8") as f:
            for line in f:
                key, sep, value = line.rstrip("\r\n").partition(": ")
                if sep and key in ("merge base", "head") and value.strip():
                    values[key] = value.strip()
    except (OSError, UnicodeDecodeError):
        pass
    if len(values) != 2:
        raise Refused("no packet/meta.txt with merge base: and head: lines")
    return values["merge base"], values["head"]


def write_status(run, name, text, fresh=False):
    """Set the line of `name` in sources-status.txt (fresh: drop every other line first)."""
    path = os.path.join(run, STATUS)
    lines = {}
    if not fresh and os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                key = line.partition(":")[0]
                if key in NAMES:
                    lines[key] = line.rstrip("\r\n")
    if name:
        lines[name] = "%s: %s" % (name, text)
    with open(path, "w", encoding="utf-8") as f:
        for key in NAMES:
            if key in lines:
                f.write(lines[key] + "\n")
    return "%s: %s" % (name, text) if name else ""


def check(run):
    if not os.path.isdir(run):
        raise Refused("not a folder")
    merge_base, head = read_meta(run)
    if os.path.exists(os.path.join(run, "report.md")):
        raise Refused("already verified (report.md is there); start a new run")
    rc, now = git("rev-parse", "HEAD")
    reasons = {}
    if rc != 0 or now != head:
        why = "HEAD is %s, not the run's head %s (the reviewer reads the checked-out files)" % (
            now[:12] or "unknown", head[:12])
        reasons = {n: why for n in NAMES}
    else:
        rc, origin = git("rev-parse", "--verify", "-q", "origin/HEAD")
        if rc != 0:
            reasons["security-review"] = ("no origin/HEAD (it takes no base and always diffs "
                                          "against origin/HEAD)")
        else:
            rc, mb = git("merge-base", "origin/HEAD", "HEAD")
            if rc != 0 or mb != merge_base:
                _, name = git("rev-parse", "--abbrev-ref", "origin/HEAD")
                reasons["security-review"] = (
                    "it diffs against origin/HEAD (%s), whose merge base with the head is %s, "
                    "not the run's %s" % (name or origin[:12], mb[:12] or "none", merge_base[:12]))
    write_status(run, None, None, fresh=True)
    for name in NAMES:
        if name in reasons:
            write_status(run, name, "not run: " + reasons[name])
    out = ["merge base: " + merge_base, "head: " + head]
    out += ["%s: %s" % (n, "not run: " + reasons[n] if n in reasons else "ready") for n in NAMES]
    return out


def one_line(text):
    return re.sub(r"\s+", " ", text).strip()


def clean_path(path, root=None):
    """A path relative to the repository: code-review writes repo-rooted paths such as
    `/mathlib/x.py`; an absolute path inside the repository is made relative."""
    path = path.strip().strip("`").strip()
    if root and path.startswith(root.rstrip("/") + "/"):
        path = path[len(root.rstrip("/")) + 1:]
    path = path.lstrip("/")
    while path.startswith("./"):
        path = path[2:]
    return path


def split_fix(text):
    """The claim (before ` Fix:`) and the whole text."""
    text = one_line(text)
    claim = re.split(r"\s+Fix:\s", text, maxsplit=1)[0].strip()
    return claim or text, text


def parse_code_review(reply, root=None):
    """Return (items, pre-existing count); each item (path, line, order severity, claim, evidence)."""
    items, pre = [], 0
    rows = None
    for block in re.findall(r"```(?:json)?\s*\n(.*?)```", reply, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        if isinstance(data, list):
            rows = data
            break
    if rows is None:
        stripped = reply.strip()
        if stripped.startswith("["):
            try:
                data = json.loads(stripped)
                rows = data if isinstance(data, list) else None
            except ValueError:
                rows = None
    if rows is not None:
        for r in rows:
            if not isinstance(r, dict):
                continue
            sev = str(r.get("severity") or "").strip().lower()
            path = clean_path(str(r.get("file") or r.get("path") or ""), root)
            line = r.get("line")
            text = str(r.get("summary") or r.get("short_summary") or "")
            if sev == "pre_existing":
                pre += 1
                continue
            if not path or type(line) is not int or line < 1 or not text.strip():
                continue
            claim, whole = split_fix(text)
            scenario = one_line(str(r.get("failure_scenario") or ""))
            items.append((path, line, CODE_SEVERITY.get(sev, "medium"), claim,
                          whole + (" Failure scenario: " + scenario if scenario else "")))
        return items, pre
    for raw in reply.splitlines():
        m = CODE_LINE.match(raw)
        if not m:
            continue
        path, line, sev, text = (clean_path(m.group(1), root), int(m.group(2)),
                                 m.group(3).lower(), m.group(4))
        if sev == "pre_existing":
            pre += 1
            continue
        if line < 1 or not path:
            continue
        claim, whole = split_fix(text)
        items.append((path, line, CODE_SEVERITY.get(sev, "medium"), claim, whole))
    return items, pre


def parse_security_review(reply, root=None):
    items = []
    cur = None
    blocks = []
    for raw in reply.splitlines():
        m = VULN.match(raw.strip())
        if m:
            cur = {"title": one_line(m.group(1)), "path": clean_path(m.group(2), root),
                   "line": int(m.group(3)), "fields": {}, "last": None}
            blocks.append(cur)
            continue
        if cur is None:
            continue
        if raw.lstrip().startswith("#"):
            cur = None
            continue
        b = BULLET.match(raw)
        if b:
            key = b.group(1).strip().lower()
            cur["fields"][key] = b.group(2).strip()
            cur["last"] = key
        elif raw.strip() and cur["last"]:
            cur["fields"][cur["last"]] += " " + raw.strip()
    for b in blocks:
        if b["line"] < 1 or not b["path"]:
            continue
        f = b["fields"]
        sev = SECURITY_SEVERITY.get(f.get("severity", "").strip("* ").split(" ")[0].lower(),
                                    "medium")
        desc = one_line(f.get("description", ""))
        claim = "%s: %s" % (b["title"], desc) if desc else b["title"]
        parts = [("Exploit scenario", f.get("exploit scenario")),
                 ("Recommendation", f.get("recommendation"))]
        evidence = " ".join("%s: %s" % (k, one_line(v)) for k, v in parts if v)
        items.append((b["path"], b["line"], sev, claim, evidence or claim))
    return items, 0


def add(run, name, reply_path):
    if not os.path.isdir(run):
        raise Refused("not a folder")
    try:
        with open(reply_path, encoding="utf-8", errors="replace") as f:
            reply = f.read()
    except OSError as e:
        print(write_status(run, name, "not run: reply not readable (%s)" % e.strerror))
        raise Refused(None)
    if not reply.strip():
        print(write_status(run, name, "not run: empty reply"))
        raise Refused(None)
    path = os.path.join(run, "candidates.json")
    rows = []
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                rows = json.load(f)
        except (OSError, ValueError) as e:
            raise Refused("candidates.json does not parse: %s" % e)
        if not isinstance(rows, list):
            raise Refused("candidates.json is not a JSON list")
    if any(isinstance(r, dict) and r.get("source") == name for r in rows):
        raise Refused("candidates.json already has %s rows; start a new run" % name)
    parse = parse_code_review if name == "code-review" else parse_security_review
    rc, root = git("rev-parse", "--show-toplevel")
    items, pre = parse(reply, os.path.realpath(root) if rc == 0 and root else None)
    n = max([int(r["candidate"][1:]) for r in rows if isinstance(r, dict)
             and re.fullmatch(r"C[0-9]+", str(r.get("candidate")))] + [0])
    new = []
    for p, line, sev, claim, evidence in items:
        n += 1
        new.append({"candidate": "C%d" % n, "source": name, "path": p, "line": line,
                    "order_severity": sev, "claim": claim, "evidence": evidence,
                    "outcome": None})
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(rows + new, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)
    text = "ok, %d candidate%s" % (len(new), "" if len(new) == 1 else "s")
    if name == "code-review":
        text += " (%d pre-existing dropped)" % pre
    out = [write_status(run, name, text)]
    out += ["%s %s:%d %s" % (r["candidate"], r["path"], r["line"], r["claim"]) for r in new]
    return out


def main(argv):
    mode = argv[1] if len(argv) > 1 else ""
    usage = ("usage: sources.py check <run> | add <run> <name> <reply file> | "
             "not-run <run> <name> <reason...>")
    if mode == "check" and len(argv) == 3:
        pass
    elif mode == "add" and len(argv) == 5 and argv[3] in NAMES:
        pass
    elif mode == "not-run" and len(argv) >= 5 and argv[3] in NAMES and " ".join(argv[4:]).strip():
        pass
    else:
        print(usage)
        return 2
    run = os.path.abspath(argv[2])
    try:
        if mode == "check":
            print("\n".join(check(run)))
        elif mode == "add":
            print("\n".join(add(run, argv[3], argv[4])))
        else:
            if not os.path.isdir(run):
                raise Refused("not a folder")
            print(write_status(run, argv[3], "not run: " + one_line(" ".join(argv[4:]))))
    except Refused as e:
        if e.args[0]:
            print("run %s: %s" % (run, e.args[0]))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
