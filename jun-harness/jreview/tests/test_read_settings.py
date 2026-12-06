"""Unit tests of bin/read_settings.py, run as a program the way the skills run it, and a check
that the three copies (jreview-find, jreview-intent, jreview-verify) are the same file."""
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(os.path.dirname(HERE), "skills")
COPIES = [os.path.join(SKILLS, name, "bin", "read_settings.py")
          for name in ("jreview-find", "jreview-intent", "jreview-verify")]
READER = COPIES[0]


def run(path, stage="find"):
    proc = subprocess.run([sys.executable, READER, str(path), stage], stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, universal_newlines=True)
    return proc.returncode, proc.stdout.strip(), proc.stderr


def settings(tmp_path, text):
    path = tmp_path / "settings.yaml"
    path.write_text(text)
    return path


def test_copies_are_the_same_file():
    texts = [open(p, "rb").read() for p in COPIES]
    assert texts[0] == texts[1] == texts[2]
    for p in COPIES:
        assert os.access(p, os.X_OK), p


@pytest.mark.parametrize("text, stage, want", [
    ("roles:\n  review: {model: haiku, effort: low}\n", "find", "find: model haiku, effort low"),
    ("roles:\n  review: {model: opus}\n", "verify", "verify: model opus, effort default"),
    ("format: 1\nroles:\n  review: { engine: claude, model: sonnet, effort: max }\n", "intent",
     "intent: model sonnet, effort max"),
    ("roles:\n  review:\n    model: fable\n    effort: xhigh\n", "find", "find: model fable, effort xhigh"),
    ("# comment\nroles:\n  review: {model: \"haiku\", effort: 'medium'}  # trailing\n", "find",
     "find: model haiku, effort medium"),
    # per-stage line: its keys win, the rest come from review
    ("roles:\n  review: {model: sonnet, effort: high}\n  verify: {model: opus}\n", "verify",
     "verify: model opus, effort high"),
    ("roles:\n  review: {model: sonnet, effort: high}\n  verify: {model: opus}\n", "find",
     "find: model sonnet, effort high"),
    ("roles:\n  review: {model: sonnet}\n  find: {effort: low}\n", "find", "find: model sonnet, effort low"),
    # other top-level keys and other roles (a jflow engines file) are ignored
    ("format: 1\nother:\n  x: y\nroles:\n  impl: {engine: codex, model: gpt}\n"
     "  review: {model: haiku}\n", "find", "find: model haiku, effort default"),
])
def test_valid(tmp_path, text, stage, want):
    rc, out, _ = run(settings(tmp_path, text), stage)
    assert (rc, out) == (0, want)


@pytest.mark.parametrize("text, stage, says", [
    ("roles:\n  review: {model: gpt-5, effort: low}\n", "find", "model gpt-5 is not one of"),
    ("roles:\n  review: {model: claude-opus-5-5}\n", "find", "model claude-opus-5-5 is not one of"),
    ("roles:\n  review: {model: haiku, effort: extreme}\n", "find", "effort extreme is not one of"),
    ("roles:\n  review: {effort: low}\n", "find", "no model"),
    ("roles:\n  review: {model: haiku, efort: low}\n", "find", "unknown key efort"),
    ("roles:\n  review: {engine: codex, model: haiku}\n", "find", "engine codex is not supported"),
    ("format: 2\nroles:\n  review: {model: haiku}\n", "find", "format 2 is not supported"),
    ("model: haiku\n", "find", "no roles: section"),
    ("roles:\n  impl: {model: haiku}\n", "verify", "no roles.review line"),
    ("roles:\n  verify: {model: haiku}\n", "find", "no roles.review line"),
    ("roles:\n  find: {model: haiku}\n", "find", "no roles.review line"),
    ("roles:\n  review: {effort: low}\n  find: {model: haiku}\n", "find", "no model in roles.review"),
    # every stage line present is checked, whatever stage is asked
    ("roles:\n  review: {model: sonnet}\n  verify: {model: gpt-5}\n", "find",
     "roles.verify: model gpt-5 is not one of"),
    ("roles:\n  review: {model: sonnet}\n  verify: {modle: opus}\n", "find",
     "roles.verify: unknown key modle"),
    ("roles:\n  review: {model: sonnet}\n  intent: {effort: extreme}\n", "verify",
     "roles.intent: effort extreme is not one of"),
    ("roles:\n  review: {model: sonnet}\n  find: {engine: codex}\n", "intent",
     "roles.find: engine codex is not supported"),
    ("roles:\n  review: {model: haiku, effort: default}\n", "find", "effort default is not one of"),
    ("roles:\n  review: {model: haiku\n", "find", "expected {key: value"),
    ("roles:\n  review: {model haiku}\n", "find", "is not key: value"),
    ("roles:\n  review: [haiku]\n", "find", "expected {key: value"),
    ("roles: {review: {model: haiku}}\n", "find", "must be followed by indented"),
    ("roles:\n\treview: {model: haiku}\n", "find", "tab character"),
    ("roles:\n  review: {model: haiku}\n  review: {model: opus}\n", "find", "role review given twice"),
    ("roles:\n  review: {model: haiku, model: opus}\n", "find", "key model given twice"),
    ("roles:\n  review:\n    model: haiku\n      effort: low\n", "find", "unexpected indentation"),
    ("roles:\n  review: {model: haiku}\n    effort: low\n", "find", "unexpected indentation"),
    ("just text\n", "find", "not key: value"),
    ("", "find", "no roles: section"),
])
def test_invalid(tmp_path, text, stage, says):
    rc, out, _ = run(settings(tmp_path, text), stage)
    assert rc == 1
    assert out.startswith("settings %s: " % (tmp_path / "settings.yaml"))
    assert says in out
    assert len(out.splitlines()) == 1


def test_missing_file(tmp_path):
    rc, out, _ = run(tmp_path / "no-such.yaml")
    assert rc == 1
    assert "cannot read" in out


def test_usage():
    proc = subprocess.run([sys.executable, READER, "x.yaml", "review"], stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, universal_newlines=True)
    assert proc.returncode == 2
    assert "usage" in proc.stderr


def test_scratch_engines_file_shape(tmp_path):
    # The shape tests/make_scratch.sh writes as engines.yaml.
    path = settings(tmp_path, "format: 1\nroles:\n  review: { engine: claude, model: sonnet, effort: low }\n")
    assert run(path, "verify")[:2] == (0, "verify: model sonnet, effort low")
