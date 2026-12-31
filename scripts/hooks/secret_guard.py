#!/usr/bin/env python3
"""Hook to run before a tool call: stop secret values in files and commands.

The text the call would write or run (hook_input.new_text) is checked for private key blocks and
common token shapes (GitHub, GitLab, Slack, AWS, Anthropic, OpenAI, Google, Hugging Face, Bearer). A
secret without such a shape, such as a password, is not seen.
A hit exits 2 with the file path and the kind of match on stderr. Matched text is never printed,
logged or written anywhere.
It has to run before the call: afterwards the file is already on disk. It does not stop a command
from opening a file with secrets.

Input: the JSON of the call on stdin (hook_input.py).
"""
import re
import sys

import hook_input

SHAPES = [
    ("private key block", re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})")),
    ("GitLab token", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}")),
    ("Slack token", re.compile(r"\bxox[bpas]-[A-Za-z0-9-]{10,}")),
    ("AWS access key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("OpenAI API key", re.compile(r"\bsk-(?:(?:proj|svcacct|admin)-[A-Za-z0-9_-]{20,}|[A-Za-z0-9]{40,})")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}")),
    ("Hugging Face token", re.compile(r"\bhf_[A-Za-z0-9]{30,}")),
    # With a digit, so that a long word after "bearer" in a sentence passes.
    ("Bearer token", re.compile(r"\b(?i:bearer)\s+(?=[A-Za-z._~+/-]*[0-9])[A-Za-z0-9._~+/-]{24,}=*")),
]


def findings(text):
    return [kind for kind, rx in SHAPES if rx.search(text)]


def main():
    data = hook_input.load()
    hits = findings(hook_input.new_text(data))
    if not hits:
        return 0
    inp = hook_input.tool_input(data)
    path = inp.get("file_path") or inp.get("notebook_path")
    where = f"the new content of {path}" if path else "the command or text"
    print(f"Blocked by secret_guard: {where} contains a secret ({', '.join(hits)}). Never write a "
          "secret value down: use its name, and let the environment give the value at run time.",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
