#!/usr/bin/env python3
"""jverify-static: runs the Go build, the static checkers and a secret scan on the
merge-base and on the head of a change, and reports only the findings the change adds
(layer 2). Python 3.9 or newer; runs no test or program of the repository.

usage: static.py [--repo DIR] [--base REF] [--head REF] [--vulndb DIR] [--out DIR]

Each commit is written out of git objects into its own temporary folder (tree.py). The
checkers' settings come from the base: the head's staticcheck.conf, .gitleaks.toml and
.gitleaksignore are replaced by the base's, so a change cannot loosen its own checks.
Exit codes: 0 pass, 1 fail, 2 unknown, 3 usage or git error.

Checks (fail on anything new on the head; a checker that is missing or cannot run on both
sides is unknown):
  S-build        go build ./... passes on the base and not on the head
  S-tidy         lines go mod tidy would add to or remove from go.mod and go.sum
  S-vet          go vet findings (go vet also compiles the tests)
  S-staticcheck  staticcheck findings
  S-vuln         govulncheck: a vulnerable function the code calls; offline database only
  S-format       changed .go files that gofmt would change
  S-secrets      gitleaks findings in the changed files
"""
import argparse
import json
import os
import shutil
import stat
import sys
import tempfile

from checkers import (ToolMissing, go_env, parse_gitleaks, parse_govulncheck, parse_staticcheck,
                      parse_vet, rel, run as run_cmd, split_new)
from gitread import Blobs, GitError, changed_files, git
from tree import Tree, TreeError

SKILL = "jverify-static"
SHOWN = 30
ALLOW = b"gitleaks" + b":allow"           # in parts, so this file does not carry the marker
PINNED = ("staticcheck.conf", ".gitleaks.toml", ".gitleaksignore")
INSTALL = {
    "go": "install Go (brew install go)",
    "staticcheck": "go install honnef.co/go/tools/cmd/staticcheck@v0.8.2",
    "govulncheck": "go install golang.org/x/vuln/cmd/govulncheck@v1.10.0",
    "gitleaks": "brew install gitleaks",
    "gofmt": "install Go (brew install go)",
}


class Unknown(Exception):
    """A check that cannot give an answer."""


def _settings(tree):
    """{path: ("link", target) or ("file", bytes)} for every checker settings file."""
    found = {}
    for folder, _dirs, files in os.walk(tree.root):    # does not follow folder links
        for f in files:
            if f in PINNED:
                full = os.path.join(folder, f)
                path = os.path.relpath(full, tree.root)
                if os.path.islink(full):
                    found[path] = ("link", os.readlink(full))
                else:
                    with open(full, "rb") as fh:
                        found[path] = ("file", fh.read())
    return found


def pin_settings(head, base):
    """Replace the head's checker settings by the base's. Returns the paths that differed.
    Raises TreeError when a base settings file would land outside the head's tree."""
    on_head, on_base = _settings(head), _settings(base)
    differed = []
    real_root = os.path.realpath(head.root)
    for path in sorted(set(on_head) | set(on_base)):
        if on_head.get(path) == on_base.get(path):
            continue
        differed.append(path)
        target = os.path.join(head.root, path)
        if path in on_head:
            os.remove(target)
        if path in on_base:
            folder = os.path.dirname(target)
            os.makedirs(folder, exist_ok=True)
            if not (os.path.realpath(folder) + os.sep).startswith(real_root + os.sep):
                raise TreeError(f"{path}: its folder leads outside the head's tree")
            kind, data = on_base[path]
            if kind == "link":
                os.symlink(data, target)
            else:
                Tree._write(target, data, False, path)
    return differed


def modules(changes, trees):
    """Module folders the change touches, from both trees; every module for go.work."""
    out = set()
    for f in changes:
        if os.path.basename(f.path) in ("go.work", "go.work.sum"):
            for t in trees:
                out |= set(t.modules)
            continue
        for t in trees:
            mod = t.module_of(os.path.dirname(f.path) or ".")
            if mod is not None:
                out.add(mod)
    return sorted(out)


class Side:
    def __init__(self, tree, log, opts):
        self.tree, self.log, self.opts = tree, log, opts
        self.env = go_env(tree.tmp)

    def cmd(self, argv, mod=".", timeout_s=900):
        try:
            return run_cmd(argv, os.path.join(self.tree.root, mod), self.log, self.env, timeout_s)
        except ToolMissing as e:
            raise Unknown(f"{e} is not installed: {INSTALL.get(str(e), '')}") from e

    def build(self, mod):
        """None when it builds, else the last lines of the error."""
        code, out, err = self.cmd(["go", "build", "./..."], mod)
        if code is None:
            raise Unknown(f"go build in {mod} ran past the time limit")
        return None if code == 0 else "\n".join((out + err).strip().splitlines()[-5:])

    def untidy(self, mod):
        """The lines `go mod tidy -diff` would add or remove, as {"go.mod: +line", ...}."""
        code, out, err = self.cmd(["go", "mod", "tidy", "-diff"], mod)
        if code == 0:
            return set()
        if code != 1 or not out.startswith("diff "):
            raise Unknown(f"go mod tidy in {mod} did not run: " + " | ".join(err.strip().splitlines()[-3:]))
        lines, file = set(), ""
        for line in out.splitlines():
            if line.startswith("diff "):
                file = os.path.join(mod, os.path.basename(line.split()[-1])) if mod != "." else \
                    os.path.basename(line.split()[-1])
            elif line[:1] in "+-" and not line.startswith(("+++", "---")) and line[1:].strip():
                lines.add(f"{file}: {line[0]} {line[1:].strip()}")
        return lines

    def vet(self, mod):
        code, out, err = self.cmd(["go", "vet", "-json", "./..."], mod)
        found = parse_vet(err + out, self.tree.root, os.path.join(self.tree.root, mod))
        if code is None or (code != 0 and not found):
            raise Unknown(f"go vet in {mod} did not run: " + " | ".join((err or out).strip().splitlines()[-3:]))
        return found

    def staticcheck(self, mod):
        code, out, err = self.cmd(["staticcheck", "-f", "json", "./..."], mod)
        found = parse_staticcheck(out, self.tree.root)
        if code is None or (code not in (0, 1)) or (code == 1 and not found):
            raise Unknown(f"staticcheck in {mod} did not run: " + " | ".join(err.strip().splitlines()[-3:]))
        if any(f.rule == "compile" for f in found):
            raise Unknown(f"staticcheck in {mod} could not compile the code")
        return found

    def vuln(self, mod):
        db = self.opts.vulndb
        if not os.path.isfile(os.path.join(db, "index", "db.json")):
            raise Unknown(f"no vulnerability database in {db}: run "
                          f"scripts/update-vulndb.sh --dir {db} --apply")
        code, out, err = self.cmd(["govulncheck", "-json", "-db", "file://" + os.path.abspath(db), "./..."], mod)
        if code != 0:
            raise Unknown(f"govulncheck in {mod} did not run: " + " | ".join(err.strip().splitlines()[-3:]))
        return parse_govulncheck(out)

    def inside(self, path):
        """Whether path is a regular file of this tree (not reached through a link)."""
        full = os.path.join(self.tree.root, path)
        real = os.path.realpath(full)
        return (os.path.isfile(full) and not os.path.islink(full)
                and real.startswith(os.path.realpath(self.tree.root) + os.sep))

    def unformatted(self, paths):
        paths = [p for p in paths if self.inside(p)]
        if not paths:
            return set()
        code, out, err = self.cmd(["gofmt", "-l", "--", *paths])
        if code is None or (code != 0 and not out.strip()):
            raise Unknown("gofmt did not run: " + " | ".join(err.strip().splitlines()[-3:]))
        return {line.strip() for line in out.splitlines() if line.strip()}

    def secrets(self, paths, scan_dir):
        """gitleaks over a copy of the given files, with the settings at the tree's root."""
        os.makedirs(scan_dir)
        for p in paths:
            src = os.path.join(self.tree.root, p)
            if self.inside(p) and os.path.basename(p) not in PINNED:
                os.makedirs(os.path.dirname(os.path.join(scan_dir, p)), exist_ok=True)
                with open(src, "rb") as fh:
                    data = fh.read()
                # An inline allow marker would let the change hide its own secret (intake
                # reports the marker); same length, so line numbers stay.
                with open(os.path.join(scan_dir, p), "wb") as fh:
                    fh.write(data.replace(ALLOW, b"gitleaks-allow"))
        argv = ["gitleaks", "dir", scan_dir, "--no-banner", "--redact", "--exit-code", "0",
                "--report-format", "json", "--report-path", "-"]
        config = os.path.join(self.tree.root, ".gitleaks.toml")
        if os.path.isfile(config):
            argv += ["--config", config]
        code, out, err = self.cmd(argv)
        found = parse_gitleaks(out) if code == 0 else None
        if found is None:
            raise Unknown("gitleaks did not run: " + " | ".join(err.strip().splitlines()[-3:]))
        for f in found:
            f.file = rel(f.file, scan_dir)
        return found


def compare_findings(cid, head_fn, base_fn):
    """A check from the findings of both sides."""
    try:
        head = head_fn()
    except Unknown as e:
        return {"id": cid, "status": "unknown", "why": str(e), "evidence": []}
    try:
        base = base_fn()
    except Unknown as e:
        return {"id": cid, "status": "unknown", "why": f"the base: {e}", "evidence": []}
    new, old = split_new(head, base)
    blocking = [f for f in new if f.blocks]
    listed = [f for f in new if not f.blocks]
    check = {"id": cid, "status": "fail" if blocking else "pass",
             "why": f"{len(blocking)} new findings" if blocking else "nothing new",
             "evidence": [f.show() for f in blocking[:SHOWN]],
             "base_findings": len(old)}
    if listed:
        check["listed"] = [f.show() for f in listed[:SHOWN]]
    return check


def per_module(mods, fn):
    def collect():
        out = []
        for mod in mods:
            out += fn(mod)
        return out
    return collect


def run(repo, base_ref, head_ref, opts, folder):
    head = git(repo, "rev-parse", "--verify", f"{head_ref}^{{commit}}").strip()
    base_tip = git(repo, "rev-parse", "--verify", f"{base_ref}^{{commit}}").strip()
    base = git(repo, "merge-base", base_tip, head).strip()
    result = {"schema": 1, "skill": SKILL, "head": head, "base": base, "base_ref": base_ref,
              "base_tip": base_tip, "status": "pass", "checks": [], "needs_person": [], "notes": [],
              "modules": []}
    notes = result["notes"]
    if head_ref == "HEAD" and git(repo, "status", "--porcelain", "--untracked-files=normal").strip():
        notes.append("uncommitted or untracked files are not checked: commit them and run again")
    os.makedirs(folder, exist_ok=True)
    log = os.path.join(folder, "static.log")
    open(log, "w", encoding="utf-8").close()
    work = tempfile.mkdtemp(prefix="jverify-static-")
    blobs = Blobs(repo)
    try:
        changes = changed_files(repo, base, head, blobs)
        if not changes:
            return _unknown(result, "the change is empty: head is on the base branch; check --base")
        base_tree = Tree(repo, base, os.path.join(work, "base"), blobs)
        head_tree = Tree(repo, head, os.path.join(work, "head"), blobs)
        blobs.close()
        blobs = None
        for path in pin_settings(head_tree, base_tree):
            notes.append(f"{path} differs on the head; the base's copy was used")
        mods = modules(changes, (base_tree, head_tree))
        result["modules"] = mods
        h, b = Side(head_tree, log, opts), Side(base_tree, log, opts)
        changed = [f.path for f in changes if f.status != "deleted" and not f.submodule]
        checks = []
        if any(f.path.endswith(".go") for f in changes) and not mods:
            checks.append({"id": "S-build", "status": "unknown",
                           "why": "Go files changed, but no go.mod above them was found", "evidence": []})
        built = [m for m in mods if m in head_tree.modules]
        if built:
            checks.append(build_check(h, b, built))
            if checks[-1]["status"] == "pass":
                checks.append(tidy_check(h, b, built))
                checks.append(compare_findings("S-vet", per_module(built, h.vet), per_module(built, b.vet)))
                checks.append(compare_findings("S-staticcheck", per_module(built, h.staticcheck),
                                               per_module(built, b.staticcheck)))
                checks.append(compare_findings("S-vuln", per_module(built, h.vuln), per_module(built, b.vuln)))
        go_files = [p for p in changed if p.endswith(".go")]
        if go_files:
            checks.append(format_check(h, b, go_files))
        checks.append(compare_findings("S-secrets", lambda: h.secrets(changed, os.path.join(work, "scan-head")),
                                       lambda: b.secrets(changed, os.path.join(work, "scan-base"))))
        result["checks"] = checks
        for c in checks:
            for item in c.get("listed", []):
                result["needs_person"].append({"rule": c["id"], "evidence": item,
                                               "why": "new, but not called or not blocking; worth a look"})
        statuses = {c["status"] for c in checks}
        result["status"] = "fail" if "fail" in statuses else "unknown" if "unknown" in statuses else "pass"
        return result
    except TreeError as e:
        return _unknown(result, f"cannot write the commit out: {e}")
    finally:
        if blobs is not None:
            blobs.close()
        _remove(work)


def build_check(h, b, mods):
    try:
        broken = {m: e for m in mods if (e := h.build(m))}
        base_broken = {m for m in broken if m in b.tree.modules and b.build(m)}
    except Unknown as e:
        return {"id": "S-build", "status": "unknown", "why": str(e), "evidence": []}
    new = {m: e for m, e in broken.items() if m not in base_broken}
    if new:
        return {"id": "S-build", "status": "fail", "why": f"the head does not build ({len(new)} modules)",
                "evidence": [f"{m}: {e}" for m, e in sorted(new.items())]}
    if broken:
        return {"id": "S-build", "status": "unknown", "why": "the base does not build either",
                "evidence": sorted(broken)}
    return {"id": "S-build", "status": "pass", "why": "builds", "evidence": []}


def tidy_check(h, b, mods):
    try:
        new = set()
        for m in mods:
            lines = h.untidy(m)
            if lines and m in b.tree.modules:
                lines -= b.untidy(m)
            new |= lines
    except Unknown as e:
        return {"id": "S-tidy", "status": "unknown", "why": str(e), "evidence": []}
    if new:
        return {"id": "S-tidy", "status": "fail", "why": "go mod tidy would change go.mod or go.sum "
                "(an unused or missing requirement)", "evidence": sorted(new)[:SHOWN]}
    return {"id": "S-tidy", "status": "pass", "why": "nothing new to tidy", "evidence": []}


def format_check(h, b, paths):
    try:
        new = sorted(h.unformatted(paths) - b.unformatted(paths))
    except Unknown as e:
        return {"id": "S-format", "status": "unknown", "why": str(e), "evidence": []}
    if new:
        return {"id": "S-format", "status": "fail", "why": f"gofmt would change {len(new)} files; run gofmt -w",
                "evidence": new[:SHOWN]}
    return {"id": "S-format", "status": "pass", "why": "formatted", "evidence": []}


def _unknown(result, why):
    result["status"] = "unknown"
    result["checks"] = [{"id": "S-run", "status": "unknown", "why": why, "evidence": []}]
    return result


def _remove(path):
    def retry(func, p, _exc):
        os.chmod(os.path.dirname(p), stat.S_IRWXU)
        if not os.path.islink(p):
            os.chmod(p, stat.S_IRWXU)
        func(p)
    if os.path.isdir(path) and os.path.basename(path).startswith("jverify-static-"):
        shutil.rmtree(path, onerror=retry)


# --- command line -------------------------------------------------------------------

def default_base(repo):
    ref = git(repo, "symbolic-ref", "-q", "refs/remotes/origin/HEAD", ok=(0, 1)).strip()
    return ref[len("refs/remotes/"):] if ref.startswith("refs/remotes/") else "main"


def out_dir(repo, head):
    common = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    return os.path.join(common, "jverify", head, SKILL)


def summary(result, path):
    lines = [f"{SKILL}: {result['status']}  (head {result['head'][:12]}, base {result['base'][:12]} "
             f"from {result['base_ref']})"]
    for c in result["checks"]:
        extra = f"  [{c['base_findings']} also on the base]" if c.get("base_findings") else ""
        lines.append(f"  {c['id']:14} {c['status']:7}  {c['why']}{extra}")
        lines += [f"                 {e}" for e in c["evidence"][:10]]
    lines += [f"  person {p['rule']}: {p['evidence']}" for p in result["needs_person"]]
    lines += [f"  note: {n}" for n in result["notes"]]
    lines.append(f"  result: {path}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="static.py", description=__doc__.split("\n", 1)[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--base")
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--vulndb", default=os.environ.get("JVERIFY_VULNDB")
                    or os.path.expanduser("~/.cache/jverify/vulndb"),
                    help="offline Go vulnerability database (default ~/.cache/jverify/vulndb)")
    ap.add_argument("--out")
    try:
        opts = ap.parse_args(argv)
    except SystemExit as e:
        return 3 if e.code else 0
    try:
        repo = git(opts.repo, "rev-parse", "--show-toplevel").strip()
        head = git(repo, "rev-parse", "--verify", f"{opts.head}^{{commit}}").strip()
        folder = opts.out or out_dir(repo, head)
        result = run(repo, opts.base or default_base(repo), opts.head, opts, folder)
        path = os.path.join(folder, "result.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
            f.write("\n")
    except GitError as e:
        print(f"{SKILL}: {e}", file=sys.stderr)
        return 3
    except Exception as e:                    # never exit 1 ("fail") for a crash
        print(f"{SKILL}: internal error: {type(e).__name__}: {e}", file=sys.stderr)
        return 3
    print(summary(result, path))
    return {"pass": 0, "fail": 1}.get(result["status"], 2)


if __name__ == "__main__":
    sys.exit(main())
