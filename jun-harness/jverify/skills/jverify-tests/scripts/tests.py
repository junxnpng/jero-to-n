#!/usr/bin/env python3
"""jverify-tests: runs the Go tests of the changed packages on the head and on the
merge-base, and reports only what the change made worse (layer 3).

usage: tests.py [--repo DIR] [--base REF] [--head REF] [--all] [--reruns N]
                [--timeout SECONDS] [--race] [--out DIR]

Both commits are written out from git objects into temporary folders (no checkout, no
.gitattributes), so uncommitted files are not tested. This runs the repository's tests:
run it only on code you would run anyway.
Exit codes: 0 pass, 1 fail, 2 unknown, 3 usage or git error.

Checks (fail unless said otherwise):
  T-build    a package's tests build on the base but not on the head
  T-fail     a test fails on every run on the head and did not fail on the base;
             a package fails (TestMain, init, a panic) when it did not on the base
  T-set      a test that passed on the base is missing or skipped on the head
  T-flaky    a failing test passes on a rerun, or a new test fails on one of its runs
             -> unknown, and listed in needs_person
Failures that the base has too are listed in needs_person, not failed.
"""
import argparse
import json
import os
import shutil
import stat
import sys
import tempfile

from gitread import Blobs, GitError, changed_files, git
from gotest import GoMissing, go_test, run_regex, top

SKILL = "jverify-tests"
MAX_RERUN = 20
SHOWN = 30


class Tree:
    """A commit written out into a folder, with the folders that hold Go files."""

    def __init__(self, repo, sha, dest, blobs):
        self.root, self.go_dirs, self.modules, self.skipped = dest, set(), {}, []
        self.tmp = dest + "-tmp"
        os.makedirs(self.tmp)
        listing = git(repo, "ls-tree", "-r", "-z", "--full-tree", sha).split("\0")
        for entry in filter(None, listing):
            meta, path = entry.split("\t", 1)
            mode, kind, obj = meta.split()
            parts = path.split("/")
            if kind != "blob" or any(p in ("", ".", "..", ".git") for p in parts):
                self.skipped.append(path)     # submodules, and names git itself refuses
                continue
            target = os.path.join(dest, *parts)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            data = blobs.data(obj) or b""
            if mode == "120000":
                os.symlink(os.fsdecode(data), target)
            else:
                with open(target, "wb") as f:
                    f.write(data)
                if mode == "100755":
                    os.chmod(target, 0o755)
            folder = os.path.dirname(path)
            if path.endswith(".go"):
                self.go_dirs.add(folder)
            if parts[-1] == "go.mod":
                for line in data.decode("utf-8", "replace").splitlines():
                    if line.strip().startswith("module "):
                        self.modules[folder] = line.split(None, 1)[1].strip().strip('"')

    def module_of(self, folder):
        roots = [m for m in self.modules if m == "" or folder == m or folder.startswith(m + "/")]
        return max(roots, key=len) if roots else None


def owner(path, tree):
    """The package folder a changed file belongs to, or None: its own folder or the
    nearest one above it that holds Go files (for test data and embedded files)."""
    folder = os.path.dirname(path)
    while True:
        parts = folder.split("/")
        if folder in tree.go_dirs and "testdata" not in parts and parts[0] != "vendor":
            return folder
        if not folder:
            return None
        folder = os.path.dirname(folder)


def targets(changes, head_tree, all_packages):
    """{module folder: [package patterns]} to run."""
    out = {}
    for f in changes:
        name = os.path.basename(f.path)
        if all_packages or name in ("go.mod", "go.sum", "go.work", "go.work.sum"):
            continue
        pkg = owner(f.path, head_tree)
        mod = head_tree.module_of(pkg) if pkg is not None else None
        if mod is not None:
            rel = pkg[len(mod):].lstrip("/")
            out.setdefault(mod, set()).add("./" + rel if rel else ".")
    whole = all_packages or any(os.path.basename(f.path) in ("go.mod", "go.sum") for f in changes)
    if whole:
        for mod in head_tree.modules:
            if all_packages or any(os.path.dirname(f.path) == mod for f in changes
                                   if os.path.basename(f.path) in ("go.mod", "go.sum")):
                out[mod] = {"./..."}
    return {m: sorted(p) for m, p in sorted(out.items())}


def exists(tree, mod, pattern):
    if pattern == "./...":
        return mod in tree.modules
    rel = pattern.removeprefix(".").lstrip("/")
    return "/".join(p for p in (mod, rel) if p) in tree.go_dirs


class Merged:
    """Runs of several modules seen as one."""

    def __init__(self):
        self.results, self.packages, self.build_failed, self.counts = {}, {}, set(), {}
        self.errors = []

    def add(self, run, code, where):
        if code is None:
            self.errors.append(f"{where}: go test ran past the time limit and was stopped")
        elif run.events == 0 and code != 0:
            self.errors.append(f"{where}: go test did not run (exit {code}): "
                               + " | ".join(run.output[-3:]))
        self.results.update(run.results)
        self.packages.update(run.packages)
        self.build_failed |= run.build_failed
        for tid, c in run.counts.items():
            self.counts[tid] = c


def run_side(tree, plan, log, opts):
    side = Merged()
    for mod, patterns in plan.items():
        patterns = [p for p in patterns if exists(tree, mod, p)]
        if patterns:
            run, code = go_test(os.path.join(tree.root, mod), patterns, log, tmpdir=tree.tmp,
                                timeout_s=opts.timeout, race=opts.race)
            side.add(run, code, mod or ".")
    return side


def rerun(tree, test_ids, count, log, opts):
    """{top-level id: (runs, failed)} of `count` more runs of each test."""
    by_pkg = {}
    for tid in test_ids:
        pkg, _, name = tid.partition(":")
        by_pkg.setdefault(pkg, []).append(name)
    out = {}
    for pkg, names in by_pkg.items():
        mod = next((m for m, path in tree.modules.items() if pkg == path or pkg.startswith(path + "/")), None)
        if mod is None:
            continue
        rel = pkg[len(tree.modules[mod]):].lstrip("/")
        run, _code = go_test(os.path.join(tree.root, mod), ["./" + rel if rel else "."], log,
                             tmpdir=tree.tmp, count=count, run_regex=run_regex(names),
                             timeout_s=opts.timeout, race=opts.race)
        for name in names:
            runs, failed = run.counts.get(f"{pkg}:{name}", (0, 0))
            out[f"{pkg}:{name}"] = (runs, failed) if runs else (count, count)   # did not start: failing
    return out


def check(cid, items, why_fail, status="fail"):
    if items:
        return {"id": cid, "status": status, "why": f"{why_fail} ({len(items)})", "evidence": items[:SHOWN]}
    return {"id": cid, "status": "pass", "why": "nothing found", "evidence": []}


def settle(side, tree, log, opts):
    """{top-level id: fail | flaky} of the side's failing tests, by rerunning them."""
    failing = sorted({top(t) for t, r in side.results.items() if r == "fail"})
    reruns = rerun(tree, failing[:MAX_RERUN], opts.reruns, log, opts) if opts.reruns else {}
    out = {}
    for tid in failing:
        runs, failed = reruns.get(tid, (0, 0))
        out[tid] = "flaky" if runs and failed < runs else "fail"
    return out, reruns, failing


def compare(head, base, head_tree, base_tree, log, opts):
    """(checks, needs_person, notes, counts)"""
    person, notes = [], []
    base_ok = not base.errors
    # T-build
    build = sorted(p for p in head.build_failed if p not in base.build_failed)
    both = sorted(p for p in head.build_failed if p in base.build_failed)
    # T-fail and T-flaky: failing top-level tests, rerun
    head_state, reruns, failing = settle(head, head_tree, log, opts)
    base_state = settle(base, base_tree, log, opts)[0] if base_ok else {}
    new_fail, flaky, old_fail = [], [], []
    for tid in failing:
        runs, failed = reruns.get(tid, (0, 0))
        if head_state[tid] == "flaky":
            text = f"{tid}: failed, then passed {runs - failed} of {runs} reruns"
            if tid in base_state:
                old_fail.append(f"{text}; unstable on the base too")
            else:
                flaky.append(text)
        elif base_state.get(tid) == "fail":
            old_fail.append(tid)
        else:
            new_fail.append(tid + ("" if runs else " (not rerun: too many failing tests)"))
    pkg_fail = sorted(p for p, r in head.packages.items() if r == "fail" and p not in head.build_failed
                      and not any(t.startswith(p + ":") for t in failing))
    for p in pkg_fail:
        if base.packages.get(p) == "fail":
            old_fail.append(f"{p} (package)")
        else:
            new_fail.append(f"{p}: the package failed with no failing test (TestMain, init or a panic)")
    # T-set
    missing, skipped = [], []
    if base_ok:
        for tid, r in sorted(base.results.items()):
            pkg = tid.partition(":")[0]
            ran_on_base = r == "pass" or base_state.get(top(tid)) == "flaky"
            if not ran_on_base or pkg not in head.packages or pkg in head.build_failed:
                continue
            if head.results.get(tid) == "skip":
                skipped.append(f"{tid}: passed on the base, skipped on the head")
            elif tid == top(tid) and tid not in head.results:
                missing.append(f"{tid}: passed on the base, did not run on the head")
    # new tests: run more times to see whether they are stable
    new = sorted(t for t in head.counts if t not in base.counts and head.results.get(t) == "pass")
    if new and opts.reruns and base_ok:
        for tid, (runs, failed) in rerun(head_tree, new[:MAX_RERUN], opts.reruns, log, opts).items():
            if failed:
                flaky.append(f"{tid}: a new test that failed {failed} of {runs} reruns")
    checks = [check("T-build", build, "tests no longer build"),
              check("T-fail", new_fail, "tests fail on the head and not on the base"),
              check("T-set", missing + skipped, "tests that ran on the base do not run on the head"),
              check("T-flaky", flaky, "tests whose result changes from run to run", status="unknown")]
    if not base_ok:
        checks[2] = {"id": "T-set", "status": "unknown", "why": "the base's tests could not run",
                     "evidence": base.errors[:3]}
    person += [{"rule": "T-flaky", "evidence": e, "why": "an unstable test hides real failures"}
               for e in flaky]
    person += [{"rule": "T-fail", "evidence": t, "why": "fails on the base too; not caused by this change"}
               for t in old_fail]
    if both:
        checks[0] = {"id": "T-build", "status": "unknown", "why": "tests do not build on the base either",
                     "evidence": both[:SHOWN]}
    if len(failing) > MAX_RERUN:
        notes.append(f"{len(failing)} failing tests; only the first {MAX_RERUN} were rerun")
    counts = {"head_tests": sum(r != "skip" for r in head.results.values()),
              "head_failed": len(failing), "head_skipped": sum(r == "skip" for r in head.results.values()),
              "base_tests": sum(r != "skip" for r in base.results.values()), "new_tests": len(new)}
    return checks, person, notes, counts


def run(repo, base_ref, head_ref, opts, folder):
    head = git(repo, "rev-parse", "--verify", f"{head_ref}^{{commit}}").strip()
    base_tip = git(repo, "rev-parse", "--verify", f"{base_ref}^{{commit}}").strip()
    base = git(repo, "merge-base", base_tip, head).strip()
    result = {"schema": 1, "skill": SKILL, "head": head, "base": base, "base_ref": base_ref,
              "base_tip": base_tip, "status": "pass", "checks": [], "needs_person": [], "notes": [],
              "packages": {}, "counts": {}}
    if head_ref == "HEAD" and git(repo, "status", "--porcelain", "--untracked-files=normal").strip():
        result["notes"].append("uncommitted or untracked files are not tested: commit them and run again")
    os.makedirs(folder, exist_ok=True)
    log = os.path.join(folder, "test.log")
    open(log, "w", encoding="utf-8").close()
    work = tempfile.mkdtemp(prefix="jverify-tests-")
    blobs = Blobs(repo)
    try:
        changes = changed_files(repo, base, head, blobs)
        head_tree = Tree(repo, head, os.path.join(work, "head"), blobs)
        plan = targets(changes, head_tree, opts.all)
        result["packages"] = plan
        if not changes:
            return _unknown(result, "the change is empty: head is on the base branch; check --base")
        if not plan:
            result["notes"].append("no Go package is touched by the change; no test was run")
            result["checks"] = [{"id": "T-run", "status": "pass", "why": "nothing to run", "evidence": []}]
            return result
        base_tree = Tree(repo, base, os.path.join(work, "base"), blobs)
        blobs.close()
        blobs = None
        head_run = run_side(head_tree, plan, log, opts)
        if head_run.errors:
            return _unknown(result, *head_run.errors)
        base_run = run_side(base_tree, plan, log, opts)
        checks, person, notes, counts = compare(head_run, base_run, head_tree, base_tree, log, opts)
        result.update(checks=checks, needs_person=person, counts=counts)
        result["notes"] += notes + [f"base: {e}" for e in base_run.errors]
        if head_tree.skipped:
            result["notes"].append(f"not written out (submodules and the like): {head_tree.skipped[:5]}")
        statuses = {c["status"] for c in checks}
        result["status"] = "fail" if "fail" in statuses else "unknown" if "unknown" in statuses else "pass"
        if counts["head_tests"] == 0 and result["status"] == "pass":
            result["status"] = "unknown"
            result["notes"].append("no test ran in the changed packages")
        return result
    except GoMissing as e:
        return _unknown(result, str(e))
    finally:
        if blobs is not None:
            blobs.close()
        _remove(work)


def _unknown(result, *why):
    result["status"] = "unknown"
    result["checks"] = [{"id": "T-run", "status": "unknown", "why": why[0], "evidence": list(why[1:])}]
    return result


def _remove(path):
    """Remove the temporary folder this run made, also files the tests made read-only."""
    def retry(func, p, _exc):
        os.chmod(os.path.dirname(p), stat.S_IRWXU)
        if not os.path.islink(p):
            os.chmod(p, stat.S_IRWXU)
        func(p)
    if os.path.isdir(path) and os.path.basename(path).startswith("jverify-tests-"):
        shutil.rmtree(path, onexc=retry)


# --- command line -------------------------------------------------------------------

def default_base(repo):
    ref = git(repo, "symbolic-ref", "-q", "refs/remotes/origin/HEAD", ok=(0, 1)).strip()
    return ref.removeprefix("refs/remotes/") if ref else "main"


def out_dir(repo, head):
    common = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    return os.path.join(common, "jverify", head, SKILL)


def summary(result, path):
    c = result["counts"]
    lines = [f"{SKILL}: {result['status']}  (head {result['head'][:12]}, base {result['base'][:12]} "
             f"from {result['base_ref']})"]
    if c:
        lines.append(f"  head: {c['head_tests']} tests ran, {c['head_failed']} failed, {c['head_skipped']} "
                     f"skipped; base: {c['base_tests']} ran; new tests: {c['new_tests']}")
    for ch in result["checks"]:
        lines.append(f"  {ch['id']:8} {ch['status']:7}  {ch['why']}")
        lines += [f"           {e}" for e in ch["evidence"][:10]]
    lines += [f"  person {p['rule']}: {p['evidence']}  ({p['why']})" for p in result["needs_person"]]
    lines += [f"  note: {n}" for n in result["notes"]]
    lines.append(f"  result: {path}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="tests.py", description=__doc__.split("\n", 1)[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--base")
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--all", action="store_true", help="run every package, not only the changed ones")
    ap.add_argument("--reruns", type=int, default=3, help="runs of a failing or new test (default 3)")
    ap.add_argument("--timeout", type=int, default=300, help="go test -timeout per package, in seconds")
    ap.add_argument("--race", action="store_true", help="run with the race detector")
    ap.add_argument("--out")
    try:
        opts = ap.parse_args(argv)
    except SystemExit as e:
        return 3 if e.code else 0
    if opts.reruns < 0 or opts.timeout <= 0:
        print(f"{SKILL}: --reruns must be 0 or more and --timeout more than 0", file=sys.stderr)
        return 3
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
