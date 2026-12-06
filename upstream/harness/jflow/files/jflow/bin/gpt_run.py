#!/usr/bin/env python3
"""Run one GPT review command under a subreaper (jflow, docs/gpt-review.md).

Usage: gpt_run.py <grant fd> <out> <rc> <command...>

Started by the delivery tick, detached, with JFLOW_GPT_RUN=<queue id> and
JFLOW_GPT_WRAPPER=<queue id> in its environment. In this order:
  1. Read one byte from <grant fd> and close it. `g` is the start grant; anything else (end
     of file: the tick died or gave up) exits 125, no <rc> file, the command never started.
  2. Become a child subreaper, so every process of the run whose parent dies is handed to
     this process and stays in its parent chain. prctl failing: <rc> 126, nothing started.
  3. Start the command with stdout and stderr on <out>, stdin /dev/null, and an environment
     without JFLOW_GPT_WRAPPER. When it ends, write its exit status to <rc> (127 when the
     command does not exist, 126 when it cannot be run).
  4. Reap children until none is left, then exit. SIGTERM does nothing here (a handler, so
     the children get the default action back at exec): this process outlives every
     descendant, which is how the tick sees the run as alive.
Standard library only.
"""
import ctypes
import os
import signal
import subprocess
import sys

sys.dont_write_bytecode = True
PR_SET_CHILD_SUBREAPER = 36


def write_rc(path, status):
    """Publish the exit status in one step (a temporary file renamed over <rc>). A failure
    leaves no <rc>, which the tick reads as a lost process; it never stops the reaping."""
    tmp = f"{path}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(f"{status}\n")
        os.replace(tmp, path)
    except OSError as e:
        try:
            print(f"gpt_run: cannot write {path}: {e}", file=sys.stderr)
        except OSError:
            pass


def main(argv):
    if len(argv) < 5:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    grant_fd, out, rc, cmd = int(argv[1]), argv[2], argv[3], argv[4:]
    try:
        got = os.read(grant_fd, 1)
    except OSError:
        got = b""
    finally:
        try:
            os.close(grant_fd)
        except OSError:
            pass
    if got != b"g":
        return 125
    signal.signal(signal.SIGTERM, lambda *_: None)
    if ctypes.CDLL(None, use_errno=True).prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0) != 0:
        write_rc(rc, 126)
        return 126
    env = {k: v for k, v in os.environ.items() if k != "JFLOW_GPT_WRAPPER"}
    try:
        with open(out, "wb") as o:
            p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=o, stderr=o, env=env)
    except FileNotFoundError:
        write_rc(rc, 127)
        return 0
    except OSError:
        write_rc(rc, 126)
        return 0
    done = False
    while True:
        try:
            pid, status = os.wait()
        except ChildProcessError:
            break
        except InterruptedError:
            continue
        if pid == p.pid and not done:
            done = True
            write_rc(rc, os.waitstatus_to_exitcode(status))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
