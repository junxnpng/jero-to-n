"""Changing files of a written tree, and running gremlins on its changed lines.

gremlins finds the changed lines with `git diff`, so a tree gets a throwaway git
repository of its own: one commit with the changed Go code as the base has it, then one
with the tree as written. Nothing is read from or written to the user's repository."""
import json
import os
import shutil
import signal
import subprocess

from tree import TreeError

INSTALL = "go install github.com/go-gremlins/gremlins/cmd/gremlins@v0.7.0"
# Every mutator of gremlins 0.7.0; five are on by default.
MUTATORS = ("arithmetic-base", "conditionals-boundary", "conditionals-negation",
            "increment-decrement", "invert-assignments", "invert-bitwise", "invert-bwassign",
            "invert-logical", "invert-loopctrl", "invert-negatives", "remove-self-assignments")
STATUS = {"KILLED": "killed", "LIVED": "lived", "NOT COVERED": "not-covered",
          "TIMED OUT": "timed-out", "NOT VIABLE": "not-viable", "SKIPPED": "skipped",
          "RUNNABLE": "skipped"}
KILLED = ("killed", "timed-out")        # a mutant that ran out of time counts as killed
GIT_ENV = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "jverify",
           "GIT_AUTHOR_EMAIL": "jverify@localhost", "GIT_COMMITTER_NAME": "jverify",
           "GIT_COMMITTER_EMAIL": "jverify@localhost", "GIT_TERMINAL_PROMPT": "0"}


def put(root, path, data):
    """Make path in the tree at root hold data (bytes), or remove it (None). Refuses links,
    folders and anything outside root."""
    target = os.path.join(root, *path.split("/"))
    folder = os.path.dirname(target)
    real_root = os.path.realpath(root)
    if data is not None:
        os.makedirs(folder, exist_ok=True)
    if os.path.isdir(folder) and not (os.path.realpath(folder) + os.sep).startswith(real_root + os.sep):
        raise TreeError(f"{path}: its folder leads outside the tree")
    if os.path.lexists(target):
        if os.path.islink(target) or not os.path.isfile(target):
            raise TreeError(f"{path}: not a plain file in the written tree")
        os.unlink(target)
    if data is not None:
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
        with os.fdopen(fd, "wb") as f:
            f.write(data)


def read(root, path):
    target = os.path.join(root, *path.split("/"))
    if os.path.islink(target) or not os.path.isfile(target):
        return None
    with open(target, "rb") as f:
        return f.read()


def _git(root, *args):
    subprocess.run(["git", *args], cwd=root, env={**os.environ, **GIT_ENV}, check=True,
                   capture_output=True)


def make_repo(root, before):
    """A git repository in root whose diff from the returned commit is the change: before
    is {path: the base's bytes or None} of the changed Go code."""
    now = {path: read(root, path) for path in before}
    _git(root, "init", "-q", "--template=")
    for path, data in before.items():
        put(root, path, data)
    _git(root, "add", "-A", "--force")
    _git(root, "commit", "-q", "--allow-empty", "--no-verify", "-m", "base")
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, env={**os.environ, **GIT_ENV},
                         check=True, capture_output=True, text=True).stdout.strip()
    for path, data in now.items():
        put(root, path, data)
    _git(root, "add", "-A", "--force")
    _git(root, "commit", "-q", "--allow-empty", "--no-verify", "-m", "head")
    return sha


def available():
    return shutil.which("gremlins") is not None


def run(module_dir, base_sha, out, log, *, tmpdir, wall_s, every=False, prefix=""):
    """[mutant] of one gremlins run in module_dir, or None when it gives no report (it gives
    none when a test fails before any mutant runs) or runs past wall_s."""
    config = os.path.join(tmpdir, "gremlins-empty.yaml")   # neither the host's nor the repo's
    open(config, "w", encoding="utf-8").close()
    if os.path.exists(out):
        os.unlink(out)
    argv = ["gremlins", "unleash", "--diff", base_sha, "--output", out, "--config", config,
            "--coverpkg", "./...", "--integration"]
    argv += [f"--{m}=true" for m in MUTATORS] if every else []
    env = {k: v for k, v in os.environ.items() if k not in ("GOFLAGS", "GOWORK")}
    env.update(GOTOOLCHAIN="local", TMPDIR=tmpdir, **GIT_ENV)
    proc = subprocess.Popen(argv, cwd=module_dir, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, start_new_session=True)
    try:
        text, _ = proc.communicate(timeout=wall_s)
        code = proc.returncode
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)   # the group this command started, nothing else
        text, _ = proc.communicate()
        code = None
    with open(log, "a", encoding="utf-8") as f:
        f.write(f"$ (cd {module_dir} && {' '.join(argv)})\n{text.decode('utf-8', 'replace')}\n[exit {code}]\n")
    if code is None or not os.path.isfile(out):
        return None
    with open(out, encoding="utf-8", errors="replace") as f:
        return parse(f.read(), prefix)


def parse(text, prefix=""):
    """[{file, line, column, type, status}] of a gremlins report, or None when the text is
    not one. Mutants outside the diff (skipped) are left out; prefix is the module folder."""
    try:
        out = []
        for entry in json.loads(text)["files"]:
            for m in entry.get("mutations") or []:
                status = STATUS.get(str(m["status"]).upper().replace("_", " "))
                if status is None:
                    return None
                if status != "skipped":
                    path = str(entry["file_name"])
                    out.append({"file": f"{prefix}/{path}" if prefix else path, "line": int(m["line"]),
                                "column": int(m["column"]), "type": str(m["type"]), "status": status})
        return out
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def key(m):
    return f"{m['file']}:{m['line']}:{m['column']} {m['type']}"


def killed(mutants):
    return {key(m) for m in mutants if m["status"] in KILLED}
