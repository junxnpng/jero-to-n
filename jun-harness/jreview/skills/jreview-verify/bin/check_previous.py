#!/usr/bin/env python3
"""Check that a jreview run folder can be the --previous of a re-review (round 2).

Usage: check_previous.py <previous run folder> <run folder of this review>

Exit 0 and three lines when it can:
    previous: <previous folder, absolute>
    previous head: <head of the previous run>
    previous findings: <N>
Exit 1 and one line "previous <folder>: <what is wrong>" when it cannot: not a folder, the
same folder as the run, no packet/meta.txt with a head line, a verify that did not finish
(report.md missing or its first line not "status: complete" or "status: incomplete"), a
report with a "round: " line other than "round: 1" (at most 2 rounds), or a findings.json
that is missing or that check_findings.py (beside this file) rejects.
Exit 2 on a usage error.

Python 3.9, standard library only.
"""
import os
import re
import subprocess
import sys

FINISHED = ("status: complete", "status: incomplete")
SHA = re.compile(r"^[0-9a-f]{7,64}$")


def read_lines(path):
    """The lines of a text file, or None when it cannot be read."""
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return None


def problem(previous, run):
    """Return (what is wrong or None, head, number of findings)."""
    if not os.path.isdir(previous):
        return "not a folder", None, 0
    if os.path.realpath(previous) == os.path.realpath(run):
        return "is the run folder of this review itself", None, 0
    meta = read_lines(os.path.join(previous, "packet", "meta.txt"))
    heads = [line[len("head: "):].strip() for line in meta or [] if line.startswith("head: ")]
    if len(heads) != 1 or not SHA.match(heads[0]):
        return "no packet/meta.txt with one 'head: <sha>' line", None, 0
    report = read_lines(os.path.join(previous, "report.md"))
    if not report:
        return "no report.md: not a finished verify", None, 0
    if report[0].strip() not in FINISHED:
        return ("its verify did not finish or failed (report.md starts %r)" % report[0][:80],
                None, 0)
    rounds = [line.strip() for line in report if line.startswith("round: ")]
    if any(line != "round: 1" for line in rounds):
        return "at most 2 rounds: it is already a re-review (%s)" % rounds[0], None, 0
    findings = os.path.join(previous, "findings.json")
    if not os.path.isfile(findings):
        return "no findings.json", None, 0
    checker = os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_findings.py")
    proc = subprocess.run([sys.executable, checker, findings], stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, universal_newlines=True)
    last = (proc.stdout.strip().splitlines() or [""])[-1]
    if proc.returncode != 0:
        return "findings.json rejected by check_findings.py (%s)" % last, None, 0
    count = int(re.match(r"ok: (\d+) findings", last).group(1))
    return None, heads[0], count


def main(argv):
    if len(argv) != 3 or argv[1] in ("-h", "--help"):
        sys.stderr.write("usage: check_previous.py <previous run folder> <run folder>\n")
        return 2
    previous, run = argv[1], argv[2]
    wrong, head, count = problem(previous, run)
    if wrong:
        print("previous %s: %s" % (previous, wrong))
        return 1
    print("previous: %s" % os.path.abspath(previous))
    print("previous head: %s" % head)
    print("previous findings: %d" % count)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
