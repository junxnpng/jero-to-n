"""Unit tests of skills/jreview-verify/bin/check_previous.py, run as a program the way the
skill runs it."""
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(
    os.path.dirname(HERE), "skills", "jreview-verify", "bin", "check_previous.py"
)
HEAD = "0123456789abcdef0123456789abcdef01234567"
FINDING = {"id": "F1", "path": "pkg/a.py", "line": 3, "severity": "high",
           "claim": "Something is wrong.", "repro": None}


def run(previous, current):
    proc = subprocess.run([sys.executable, SCRIPT, str(previous), str(current)],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          universal_newlines=True)
    return proc.returncode, proc.stdout, proc.stderr


def make(tmp_path, name="r1", report="status: complete\nhead: x\n", findings=None,
         meta="base: main\nmerge base: %s\nhead: %s\n" % (HEAD, HEAD)):
    """A finished round-1 run folder; a value of None leaves that file out."""
    folder = tmp_path / name
    (folder / "packet").mkdir(parents=True)
    if meta is not None:
        (folder / "packet" / "meta.txt").write_text(meta)
    if report is not None:
        (folder / "report.md").write_text(report)
    if findings is not None:
        (folder / "findings.json").write_text(
            findings if isinstance(findings, str) else json.dumps(findings))
    return folder


def doc(*items):
    return {"schema": 1, "reviewer": {"label": "jreview"}, "findings": list(items)}


@pytest.mark.parametrize("report", [
    "status: complete\n",
    "status: incomplete\nhead: x\n",
    "status: complete\nround: 1\n",
])
def test_accepted(tmp_path, report):
    previous = make(tmp_path, report=report, findings=doc(FINDING))
    code, out, _ = run(previous, tmp_path / "r2")
    assert code == 0, out
    assert out.splitlines() == ["previous: %s" % previous, "previous head: %s" % HEAD,
                                "previous findings: 1"]


def test_accepted_with_no_findings(tmp_path):
    previous = make(tmp_path, findings=doc())
    code, out, _ = run(previous, tmp_path / "r2")
    assert code == 0 and out.splitlines()[-1] == "previous findings: 0"


@pytest.mark.parametrize("kwargs, says", [
    ({"report": "status: failed\n"}, "did not finish or failed"),
    ({"report": "status: failed (not finished)\n"}, "did not finish or failed"),
    ({"report": "# a report\n"}, "did not finish or failed"),
    ({"report": None}, "no report.md"),
    ({"report": ""}, "no report.md"),
    ({"report": "status: complete\nround: 2\nprevious: /x\n"}, "at most 2 rounds"),
    ({"report": "status: incomplete\nround: 3\n"}, "at most 2 rounds"),
    ({"findings": None}, "no findings.json"),
    ({"findings": "not json"}, "rejected by check_findings.py"),
    ({"findings": {"schema": 2, "reviewer": {"label": "j"}, "findings": []}},
     "rejected by check_findings.py"),
    ({"meta": None}, "no packet/meta.txt"),
    ({"meta": "base: main\n"}, "no packet/meta.txt"),
    ({"meta": "head: not-a-sha\n"}, "no packet/meta.txt"),
])
def test_refused(tmp_path, kwargs, says):
    kwargs.setdefault("findings", doc(FINDING))
    previous = make(tmp_path, **kwargs)
    code, out, _ = run(previous, tmp_path / "r2")
    assert code == 1, out
    assert len(out.splitlines()) == 1
    assert out.startswith("previous %s: " % previous) and says in out, out


def test_not_a_folder(tmp_path):
    code, out, _ = run(tmp_path / "missing", tmp_path / "r2")
    assert code == 1 and "not a folder" in out


def test_same_folder_as_the_run(tmp_path):
    previous = make(tmp_path, findings=doc(FINDING))
    code, out, _ = run(previous, str(previous) + "/")
    assert code == 1 and "run folder of this review itself" in out


def test_usage():
    proc = subprocess.run([sys.executable, SCRIPT, "only-one"], stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, universal_newlines=True)
    assert proc.returncode == 2 and "usage:" in proc.stderr


def test_executable():
    assert os.access(SCRIPT, os.X_OK)
