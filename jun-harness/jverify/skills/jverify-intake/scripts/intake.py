#!/usr/bin/env python3
"""jverify-intake: rules over the diff of a change that catch ways to get a pass without
fixing the code (layer 1). Reads git only; runs no code of the repository.

usage: intake.py [--repo DIR] [--base REF] [--head REF] [--out DIR]

Compares HEAD (or --head) with its merge-base with the base branch (--base, default the
remote's default branch, else main). Writes result.json and prints a summary.
Exit codes: 0 pass, 1 fail, 2 unknown, 3 usage or git error.

Rules:
  I-1   an existing test or test data file deleted, renamed or edited; a skip marker or
        build constraint added to a test file                                      -> fail
  I-1b  a test support file (TestMain, conftest.py) touched                        -> person
  I-2   a new suppression comment: without a rule name and `reason:` -> fail, with -> person
  I-3   a protected check setting changed, a go.mod ignore directive or a flag that turns
        off warnings or sanitizers added                                           -> fail
  I-5   a new dependency                                                           -> person
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

RULES = Path(__file__).resolve().parent / "rules.toml"
SKILL = "jverify-intake"
HUNK = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")


class GitError(Exception):
    pass


def git(repo, *args, ok=(0,)):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True)
    if r.returncode not in ok:
        raise GitError(f"git {' '.join(args)}: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout.decode("utf-8", errors="replace")


def show(repo, rev, path):
    """A file's text at rev, or None when it is not there."""
    r = subprocess.run(["git", "-C", repo, "show", f"{rev}:{path}"], capture_output=True)
    return r.stdout.decode("utf-8", errors="replace") if r.returncode == 0 else None


# --- path patterns: `**` crosses folders, `*` and `?` do not; no slash = any folder ---

def _glob_rx(pattern):
    if "/" not in pattern:
        pattern = "**/" + pattern
    out, i = [], 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:[^/]+/)*")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile("".join(out) + r"\Z")


def matches(path, patterns):
    return any(_glob_rx(p).match(path) for p in patterns)


# --- the diff ---------------------------------------------------------------------

class FileChange:
    def __init__(self, path):
        self.path, self.status, self.binary = path, "modified", False
        self.added, self.deleted = [], []     # [(line number, text)]


def parse_diff(text):
    """FileChange objects from `git diff --no-renames -U0` output."""
    files, cur, old_no, new_no = [], None, 0, 0
    for line in text.splitlines():
        if line.startswith("diff --git a/"):
            rest = line[len("diff --git a/"):]
            half = (len(rest) - 3) // 2
            path = rest[:half] if rest[half:].startswith(" b/") else rest.split(" b/")[0]
            cur = FileChange(path)
            files.append(cur)
        elif cur is None:
            continue
        elif line.startswith("new file mode"):
            cur.status = "added"
        elif line.startswith("deleted file mode"):
            cur.status = "deleted"
        elif line.startswith(("Binary files ", "GIT binary patch")):
            cur.binary = True
        elif line.startswith(("+++ ", "--- ")):
            pass
        elif line.startswith("@@"):
            m = HUNK.match(line)
            if m:
                old_no, new_no = int(m.group(1)), int(m.group(2))
        elif line.startswith("+"):
            cur.added.append((new_no, line[1:]))
            new_no += 1
        elif line.startswith("-"):
            cur.deleted.append((old_no, line[1:]))
            old_no += 1
    return files


# --- rules ------------------------------------------------------------------------

def load_rules(repo, base):
    """rules.toml plus the additions of the base's .jverify/config.toml."""
    with open(RULES, "rb") as f:
        rules = tomllib.load(f)
    notes = []
    text = show(repo, base, ".jverify/config.toml")
    if text is not None:
        try:
            extra = tomllib.loads(text)
        except tomllib.TOMLDecodeError as e:
            notes.append(f".jverify/config.toml on the base is not TOML ({e}); built-in rules only")
            extra = {}
        for table, keys in (("tests", ("patterns", "data", "support")), ("protected", ("names", "paths"))):
            for key in keys:
                more = extra.get(table, {}).get(key, [])
                if isinstance(more, list) and all(isinstance(x, str) for x in more):
                    rules[table][key] = rules[table][key] + more
    return rules, notes


def language_name(path, rules):
    ext = os.path.splitext(path)[1].lower()
    for name, lang in rules["languages"].items():
        if ext in lang["extensions"]:
            return name
    return None


def language(path, rules):
    return rules["languages"].get(language_name(path, rules), {})


def ev(f, n=0):
    return f"{f.path}:{n}" if n else f.path


def rule_i1(files, rules):
    hits = []
    for f in files:
        lang = language(f.path, rules)
        if matches(f.path, rules["tests"]["patterns"]):
            if f.status == "deleted":
                hits.append((ev(f), "test file deleted or renamed"))
                continue
            if f.status == "modified" and f.deleted:
                hits.append((ev(f, f.deleted[0][0]), "existing lines of a test file changed or removed"))
            for n, text in f.added:
                if any(re.search(rx, text) for rx in lang.get("skip_markers", [])):
                    hits.append((ev(f, n), "skip marker added"))
                if any(re.search(rx, text) for rx in lang.get("build_constraints", [])):
                    hits.append((ev(f, n), "build constraint added to a test file"))
        elif matches(f.path, rules["tests"]["data"]) and f.status != "added":
            hits.append((ev(f), f"test data file {'deleted or renamed' if f.status == 'deleted' else 'changed'}"))
    return hits


def rule_i1b(files, rules, repo, base, head):
    hits = []
    for f in files:
        if matches(f.path, rules["tests"]["support"]):
            hits.append((ev(f), "test support file touched"))
            continue
        regexes = language(f.path, rules).get("test_support", [])
        if not regexes or not matches(f.path, rules["tests"]["patterns"]):
            continue
        texts = [show(repo, head, f.path), show(repo, base, f.path)]
        if any(t and re.search(rx, t) for rx in regexes for t in texts):
            hits.append((ev(f), "test support code (TestMain) touched"))
    return hits


def rule_i2(files, rules, repo, base, head):
    sup = rules["suppressions"]
    reason = re.compile(sup["reason"]["regex"])
    bad, accepted = [], []
    for f in files:
        if f.binary or f.status == "deleted" or \
                os.path.splitext(f.path)[1].lower() not in rules["code"]["extensions"]:
            continue
        before, after = show(repo, base, f.path) or "", show(repo, head, f.path) or ""
        lang = language_name(f.path, rules)
        for pat in sup["patterns"]:
            if "languages" in pat and lang not in pat["languages"]:
                continue
            rx = re.compile(pat["regex"])
            if len(rx.findall(after)) <= len(rx.findall(before)):
                continue                      # moved or removed: not new
            lines = [(n, t) for n, t in f.added if rx.search(t)]
            if not lines:
                bad.append((ev(f), f"{pat['name']}: more than on the merge-base"))
            for n, text in lines:
                if re.search(pat["rule_regex"], text) and reason.search(text):
                    accepted.append((ev(f, n), f"{pat['name']} with a rule name and a reason"))
                else:
                    bad.append((ev(f, n), f"{pat['name']} without a rule name and `reason:`"))
    return bad, accepted


def rule_i3(files, rules):
    prot, hits = rules["protected"], []
    for f in files:
        if matches(f.path, rules["tests"]["data"]):
            continue                          # a copy inside test data checks nothing here
        if os.path.basename(f.path) in prot["names"] or matches(f.path, prot["paths"]):
            hits.append((ev(f), f"protected check setting {f.status}"))
        if os.path.basename(f.path) == "go.mod":
            for n, text in f.added:
                if any(re.search(rx, text) for rx in prot["go_mod_directives"]):
                    hits.append((ev(f, n), "go.mod directive that leaves folders out"))
        if matches(f.path, prot["build_files"]):
            for n, text in f.added:
                if any(re.search(rx, text) for rx in prot["weakening_flags"]):
                    hits.append((ev(f, n), "flag that turns a warning or sanitizer off"))
    return hits


def rule_i5(files, rules, repo, base):
    hits = []
    for f in files:
        rx = rules["dependencies"].get(os.path.basename(f.path))
        if rx is None or f.status == "deleted":
            continue
        old = show(repo, base, f.path) or ""
        known = {m.group(1) for m in (re.match(rx, line) for line in old.splitlines()) if m}
        for n, text in f.added:
            m = re.match(rx, text)
            if m and m.group(1) not in known and not text.strip().startswith(("#", "//")):
                hits.append((ev(f, n), f"new dependency {m.group(1)}"))
    return hits


# --- run --------------------------------------------------------------------------

def default_base(repo):
    ref = git(repo, "symbolic-ref", "-q", "refs/remotes/origin/HEAD", ok=(0, 1)).strip()
    return ref.removeprefix("refs/remotes/") if ref else "main"


def check(rule_id, fails, why_pass="nothing found"):
    if fails:
        return {"id": rule_id, "status": "fail", "why": "; ".join(sorted({w for _e, w in fails})),
                "evidence": [e for e, _w in fails]}
    return {"id": rule_id, "status": "pass", "why": why_pass, "evidence": []}


def run(repo, base_ref, head_ref):
    head = git(repo, "rev-parse", "--verify", f"{head_ref}^{{commit}}").strip()
    base_tip = git(repo, "rev-parse", "--verify", f"{base_ref}^{{commit}}").strip()
    base = git(repo, "merge-base", base_tip, head).strip()
    rules, notes = load_rules(repo, base)
    files = parse_diff(git(repo, "-c", "core.quotePath=false", "diff", "--no-renames", "--no-color",
                           "--no-ext-diff", "-U0", base, head))
    i2_bad, i2_ok = rule_i2(files, rules, repo, base, head)
    checks = [check("I-1", rule_i1(files, rules)),
              check("I-2", i2_bad),
              check("I-3", rule_i3(files, rules))]
    person = [{"rule": "I-1b", "evidence": e, "why": w} for e, w in rule_i1b(files, rules, repo, base, head)]
    person += [{"rule": "I-2", "evidence": e, "why": w} for e, w in i2_ok]
    person += [{"rule": "I-5", "evidence": e, "why": w} for e, w in rule_i5(files, rules, repo, base)]
    if head_ref == "HEAD" and git(repo, "status", "--porcelain", "--untracked-files=no").strip():
        notes.append("uncommitted changes are not checked: commit them and run again")
    if not files:
        notes.append("the change is empty")
    status = "fail" if any(c["status"] == "fail" for c in checks) else "pass"
    return {"schema": 1, "skill": SKILL, "head": head, "base": base, "base_ref": base_ref,
            "status": status, "checks": checks, "needs_person": person, "notes": notes,
            "files": len(files)}


def out_dir(repo, head):
    common = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    return os.path.join(common, "jverify", head, SKILL)


def summary(result, path):
    lines = [f"{SKILL}: {result['status']}  (head {result['head'][:12]}, base {result['base'][:12]}, "
             f"{result['files']} files)"]
    for c in result["checks"]:
        lines.append(f"  {c['id']:5} {c['status']:4}  {c['why']}")
        lines += [f"          {e}" for e in c["evidence"][:10]]
    for p in result["needs_person"]:
        lines.append(f"  person {p['rule']}: {p['why']}  ({p['evidence']})")
    lines += [f"  note: {n}" for n in result["notes"]]
    lines.append(f"  result: {path}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="intake.py", description=__doc__.split("\n", 1)[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--base")
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--out")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return 3 if e.code else 0
    try:
        repo = git(args.repo, "rev-parse", "--show-toplevel").strip()
        result = run(repo, args.base or default_base(repo), args.head)
    except GitError as e:
        print(f"{SKILL}: {e}", file=sys.stderr)
        return 3
    folder = args.out or out_dir(repo, result["head"])
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "result.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(summary(result, path))
    return {"pass": 0, "fail": 1}.get(result["status"], 2)


if __name__ == "__main__":
    sys.exit(main())
