#!/usr/bin/env python3
"""PreToolUse hook (matcher Edit|Write|MultiEdit|NotebookEdit): stop secret values in files.

Input: the hook JSON on stdin ({"tool_name", "tool_input": {...}}). The text the tool would
write (Write content, Edit/MultiEdit new_string, NotebookEdit new_source) is checked for
  - private key blocks and common token shapes (GitHub, Slack, AWS, Anthropic, Bearer);
  - the exact value of any variable in this hook's own environment whose name ends in
    _TOKEN, _SECRET, _API_KEY or _PASSWORD (values of 8+ characters).
A hit exits 2 with the file path and the kind of match (or the variable NAME) on stderr.
Matched text and variable values are never printed, logged or written anywhere.
PreToolUse, not PostToolUse: a PostToolUse hook runs after the file is already on disk.
"""
import json
import os
import re
import sys

SHAPES = [
    ("private key block", re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})")),
    ("Slack token", re.compile(r"\bxox[bpas]-[A-Za-z0-9-]{10,}")),
    ("AWS access key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("Bearer token", re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]{24,}=*")),
]
ENV_SUFFIXES = ("_TOKEN", "_SECRET", "_API_KEY", "_PASSWORD")
MIN_VALUE_LEN = 8


def new_text(tool, inp):
    if tool == "Write":
        parts = [inp.get("content")]
    elif tool == "Edit":
        parts = [inp.get("new_string")]
    elif tool == "MultiEdit":
        parts = [e.get("new_string") for e in inp.get("edits") or [] if isinstance(e, dict)]
    elif tool == "NotebookEdit":
        parts = [inp.get("new_source")]
    else:
        parts = []
    return "\n".join(p for p in parts if isinstance(p, str))


def findings(text, environ):
    out = [kind for kind, rx in SHAPES if rx.search(text)]
    for name, value in environ.items():
        if name.upper().endswith(ENV_SUFFIXES) and len(value) >= MIN_VALUE_LEN and value in text:
            out.append(f"value of ${name}")
    return out


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    inp = data.get("tool_input") or {}
    text = new_text(data.get("tool_name"), inp)
    if not text:
        return 0
    hits = findings(text, os.environ)
    if not hits:
        return 0
    path = inp.get("file_path") or inp.get("notebook_path") or "(unknown file)"
    print(f"Blocked by the secret hook: the new content of {path} contains a secret "
          f"({', '.join(hits)}). Do not write secret values into files: read them from an "
          f"environment variable at run time, or write a placeholder.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
