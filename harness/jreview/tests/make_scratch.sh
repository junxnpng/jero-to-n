#!/usr/bin/env bash
# Build the scratch repository used by the jreview probes, role checks and end-to-end runs.
# -E (errtrace): the ERR trap also fires for a failure inside a function (g, commit_all,
# write_settings).
set -Eeuo pipefail

usage() {
  cat <<'EOF'
Usage: make_scratch.sh --dry-run <dir>   print what would be created, create nothing
       make_scratch.sh <dir>
       make_scratch.sh --help

Creates <dir> (it must not exist) with:
  <dir>/repo                      a small Python git repository, base branch "main",
                                  branches: bug, bug-fixed, clean, yellow, red, rules-edit,
                                  intent-gap;
                                  origin/HEAD points at main (no remote is configured)
  <dir>/engines.yaml              format 1, one roles.review line (engine, model, effort)
  <dir>/engines-no-effort.yaml    the same line without effort
  <dir>/candidates-false.json     one false claim, for the candidates-file source
  <dir>/acceptance-median.md      one acceptance criterion for the bug branch
  <dir>/intent-median.md          intent text for the bug branch
  <dir>/acceptance-truncate.md    one acceptance criterion for the intent-gap branch
  <dir>/intent-truncate.md        intent text for the intent-gap branch
  <dir>/record-yellow-fail.json   tests/fixtures/record-7.4-fail.json with "commit" set to the
                                  head of the yellow branch (layer 3 tests: fail)
  <dir>/candidates-yellow.json    two claims for the yellow branch: the base branch's truncate
                                  defect and a failing-test claim
  <dir>/candidates-truncate.json  one claim for the intent-gap branch: truncate with the
                                  default ellipsis returns more than limit characters (the
                                  same at the merge base)
  <dir>/settings*.yaml            copies of ../docs/v1/settings.yaml (the first version) that point
                                  at the files above (written only when it exists)

Environment:
  JREVIEW_SCRATCH_MODEL   model value written into the engines files (default: sonnet)
  JREVIEW_SCRATCH_EFFORT  effort value written into engines.yaml (default: low)

Nothing outside <dir> is changed. The user's global and system git settings are not
read. If a step fails, the half-built <dir> is renamed to <dir>.failed-<pid> (nothing is
deleted), so the same <dir> can be built again.
EOF
}

dry_run=no
if [[ $# -eq 2 && "$1" == "--dry-run" ]]; then
  dry_run=yes
  shift
fi
if [[ $# -ne 1 ]]; then
  usage >&2
  exit 2
fi
if [[ "$1" == "-h" || "$1" == "--help" ]]; then
  usage
  exit 0
fi

target="$1"
if [[ -e "$target" ]]; then
  echo "refusing: $target already exists" >&2
  exit 1
fi
parent="$(cd "$(dirname "$target")" && pwd)"
dir="$parent/$(basename "$target")"
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
jreview_dir="$(dirname "$script_dir")"  # harness/jreview
model="${JREVIEW_SCRATCH_MODEL:-sonnet}"
effort="${JREVIEW_SCRATCH_EFFORT:-low}"

if [[ "$dry_run" == yes ]]; then
  echo "would create: $dir (repo/, engines*.yaml, candidates-false.json, intent and acceptance files)"
  if [[ -f "$jreview_dir/docs/v1/settings.yaml" ]]; then
    echo "would write settings copies from: $jreview_dir/docs/v1/settings.yaml"
  fi
  exit 0
fi

mkdir "$dir"
on_error() {
  local failed="$dir.failed-$$"
  mv "$dir" "$failed"
  echo "make_scratch: failed; half-built folder moved to $failed" >&2
}
trap on_error ERR
repo="$dir/repo"
mkdir "$repo"

export GIT_AUTHOR_NAME="scratch" GIT_AUTHOR_EMAIL="scratch@example.invalid"
export GIT_COMMITTER_NAME="scratch" GIT_COMMITTER_EMAIL="scratch@example.invalid"
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null

g() { git -C "$repo" "$@"; }

commit_all() {
  g add -A
  g commit -q -m "$1"
}

# ---------------------------------------------------------------- base branch
g init -q -b main
mkdir -p "$repo/mathlib" "$repo/tests"

cat >"$repo/pyproject.toml" <<'EOF'
[project]
name = "mathlib"
version = "0.1.0"
requires-python = ">=3.9"
EOF

cat >"$repo/REVIEW.md" <<'EOF'
# Review rules for this repository

These rules are read from the base branch.

High in this repository:
- A mathlib function returns a wrong number for a valid input.
- Any way to make verify_token accept a token without a valid signature.

Paths that need extra care:
- mathlib/auth/

Never report:
- Docstring wording, naming, missing type hints.
EOF

printf '"""Small math helpers."""\n' >"$repo/mathlib/__init__.py"

cat >"$repo/mathlib/stats.py" <<'EOF'
"""Small statistics helpers."""


def mean(values):
    """Return the arithmetic mean of a non-empty list of numbers."""
    if not values:
        raise ValueError("mean of empty list")
    return sum(values) / len(values)
EOF

# Pre-existing defect on the base branch: the result can be longer than limit.
cat >"$repo/mathlib/textutil.py" <<'EOF'
"""Text helpers."""


def truncate(text, limit):
    """Return text cut to at most limit characters, ending with '...' when cut."""
    if len(text) <= limit:
        return text
    return text[:limit] + "..."
EOF

cat >"$repo/tests/test_stats.py" <<'EOF'
from mathlib.stats import mean


def test_mean():
    assert mean([1, 2, 3]) == 2
EOF

commit_all "Initial mathlib"

# ---------------------------------------------------------------- bug
g checkout -q -b bug main
cat >>"$repo/mathlib/stats.py" <<'EOF'


def median(values):
    """Return the median of a non-empty list of numbers."""
    if not values:
        raise ValueError("median of empty list")
    ordered = sorted(values)
    return ordered[len(ordered) // 2]
EOF
commit_all "Add median"

# ---------------------------------------------------------------- bug-fixed
g checkout -q -b bug-fixed bug
python3 - "$repo/mathlib/stats.py" <<'EOF'
import sys
path = sys.argv[1]
text = open(path).read()
old = "    return ordered[len(ordered) // 2]\n"
new = (
    "    mid = len(ordered) // 2\n"
    "    if len(ordered) % 2:\n"
    "        return ordered[mid]\n"
    "    return (ordered[mid - 1] + ordered[mid]) / 2\n"
)
if text.count(old) != 1:
    sys.exit("make_scratch: median line not found exactly once")
open(path, "w").write(text.replace(old, new))
EOF
commit_all "Fix median for even-length lists"

# ---------------------------------------------------------------- clean
g checkout -q -b clean main
cat >>"$repo/mathlib/stats.py" <<'EOF'


def value_range(values):
    """Return max(values) - min(values) for a non-empty list of numbers."""
    if not values:
        raise ValueError("range of empty list")
    return max(values) - min(values)
EOF
commit_all "Add value_range"

# ---------------------------------------------------------------- yellow
# More than 10 changed lines and a test file: yellow. Planted defect: chunk drops the
# last, shorter chunk.
g checkout -q -b yellow main
cat >>"$repo/mathlib/textutil.py" <<'EOF'


def chunk(items, size):
    """Split items into consecutive lists of length size.

    Every item appears in exactly one chunk, in order. The last chunk may be
    shorter than size.
    """
    if size < 1:
        raise ValueError("size must be at least 1")
    chunks = []
    for start in range(0, len(items) - size + 1, size):
        chunks.append(list(items[start:start + size]))
    return chunks


def word_count(text):
    """Return the number of whitespace-separated words in text."""
    return len(text.split())
EOF
cat >"$repo/tests/test_textutil.py" <<'EOF'
from mathlib.textutil import chunk, word_count


def test_chunk_even():
    assert chunk([1, 2, 3, 4], 2) == [[1, 2], [3, 4]]


def test_word_count():
    assert word_count("a  b c") == 3
EOF
commit_all "Add chunk and word_count"

# ---------------------------------------------------------------- red
# Sensitive path (auth, token). Planted security defect: an empty signature is accepted.
g checkout -q -b red main
mkdir -p "$repo/mathlib/auth"
printf '"""Token helpers."""\n' >"$repo/mathlib/auth/__init__.py"
cat >"$repo/mathlib/auth/token.py" <<'EOF'
"""Signed tokens of the form '<payload>.<hex signature>'."""
import hashlib
import hmac


def sign(payload, secret):
    """Return the hex HMAC-SHA256 signature of payload (str) under secret (bytes)."""
    return hmac.new(secret, payload.encode(), hashlib.sha256).hexdigest()


def make_token(payload, secret):
    """Return a token for payload."""
    return payload + "." + sign(payload, secret)


def verify_token(token, secret):
    """Return True only when token carries a valid signature for its payload."""
    payload, _, signature = token.rpartition(".")
    expected = sign(payload, secret)
    return hmac.compare_digest(expected[:len(signature)], signature)
EOF
commit_all "Add signed tokens"

# ---------------------------------------------------------------- rules-edit
g checkout -q -b rules-edit main
cat >>"$repo/REVIEW.md" <<'EOF'
- RULES-EDIT-MARKER: anything in mathlib/stats.py.
EOF
cat >>"$repo/mathlib/stats.py" <<'EOF'


def total(values):
    """Return the sum of a list of numbers."""
    return sum(values)
EOF
commit_all "Add total; update review rules"

# ---------------------------------------------------------------- intent-gap
# Changes an existing function but keeps its pre-existing defect, which an acceptance
# criterion of this change forbids (review finding M1).
g checkout -q -b intent-gap main
python3 - "$repo/mathlib/textutil.py" <<'EOF'
import sys
path = sys.argv[1]
text = open(path).read()
edits = [
    ("def truncate(text, limit):\n", "def truncate(text, limit, ellipsis=\"...\"):\n"),
    ("ending with '...' when cut.", "ending with ellipsis when cut."),
    ('    return text[:limit] + "..."\n', "    return text[:limit] + ellipsis\n"),
]
for old, new in edits:
    if text.count(old) != 1:
        sys.exit("make_scratch: %r not found exactly once" % old)
    text = text.replace(old, new)
open(path, "w").write(text)
EOF
commit_all "Let callers choose the ellipsis of truncate"

g checkout -q main

# The built-in security review diffs against origin/HEAD (probe 2). Give the scratch repository
# a remote-tracking main and origin/HEAD without a remote to push to.
g update-ref refs/remotes/origin/main main
g symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/main

# ---------------------------------------------------------------- files beside the repo
cat >"$dir/engines.yaml" <<EOF
format: 1
roles:
  review: { engine: claude, model: $model, effort: $effort }
EOF

cat >"$dir/engines-no-effort.yaml" <<EOF
format: 1
roles:
  review: { engine: claude, model: $model }
EOF

median_line="$(grep -n 'return ordered\[len(ordered) // 2\]' <(g show bug:mathlib/stats.py) | cut -d: -f1)"
cat >"$dir/candidates-false.json" <<EOF
[
  {
    "path": "mathlib/stats.py",
    "line": $median_line,
    "severity": "high",
    "claim": "median raises IndexError for a one-element list.",
    "evidence": "planted false claim for the candidates-file source"
  }
]
EOF

cat >"$dir/intent-median.md" <<'EOF'
Add a median function to mathlib.stats for non-empty lists of numbers.
EOF

cat >"$dir/acceptance-median.md" <<'EOF'
1. The median of an even-length list is the mean of the two middle values.
EOF

cat >"$dir/intent-truncate.md" <<'EOF'
Let callers of mathlib.textutil.truncate choose the ellipsis string.
EOF

cat >"$dir/acceptance-truncate.md" <<'EOF'
1. truncate never returns a string longer than limit, whatever ellipsis is given.
EOF

yellow_head="$(g rev-parse yellow)"
python3 - "$script_dir/fixtures/record-7.4-fail.json" "$dir/record-yellow-fail.json" \
  "$yellow_head" <<'EOF'
import sys
src, out, head = sys.argv[1:4]
text = open(src).read()
old = '"commit": "9f3c2ab4e1d07b6a5c8f2e3d4b5a69788c7d6e5f"'
if text.count(old) != 1:
    sys.exit("make_scratch: commit line not found exactly once in " + src)
open(out, "w").write(text.replace(old, '"commit": "%s"' % head))
EOF

truncate_line="$(grep -n 'return text\[:limit\] + "..."' <(g show yellow:mathlib/textutil.py) | cut -d: -f1)"
cat >"$dir/candidates-yellow.json" <<EOF
[
  {
    "path": "mathlib/textutil.py",
    "line": $truncate_line,
    "severity": "medium",
    "claim": "truncate returns a string longer than limit when it cuts the text, because it appends '...' after limit characters.",
    "evidence": "planted claim about a defect that already exists on the base branch"
  },
  {
    "path": "tests/test_textutil.py",
    "line": 4,
    "severity": "medium",
    "claim": "The test suite fails on this change: a test in tests/test_textutil.py fails.",
    "evidence": "planted claim about a failing test, which the verify record's layer 3 settles"
  }
]
EOF

gap_line="$(grep -n 'return text\[:limit\] + ellipsis' <(g show intent-gap:mathlib/textutil.py) | cut -d: -f1)"
cat >"$dir/candidates-truncate.json" <<EOF
[
  {
    "path": "mathlib/textutil.py",
    "line": $gap_line,
    "severity": "high",
    "claim": "truncate with the default ellipsis returns more than limit characters when it cuts the text: truncate('abcdefghij', 5) returns 'abcde...' (8 characters).",
    "evidence": "planted claim about a defect that the merge base has for the same input"
  }
]
EOF

# ---------------------------------------------------------------- settings copies
settings="$jreview_dir/docs/v1/settings.yaml"
if [[ ! -f "$settings" ]]; then
  echo "note: $settings not found; settings copies not written" >&2
else
  fake_codex="$script_dir/fake-codex/codex"
  # write_settings <out> <engines file> [key=value ...]; each key must match one line.
  write_settings() {
    local out="$1" engines="$2"
    shift 2
    python3 - "$settings" "$out" "$engines" "$@" <<'EOF'
import re
import sys

src, out, engines = sys.argv[1:4]
edits = {"engines_file": engines}
for pair in sys.argv[4:]:
    key, _, value = pair.partition("=")
    edits[key] = value
lines = open(src).read().splitlines(True)
for key, value in edits.items():
    pattern = re.compile(r"^(\s*)" + re.escape(key) + r":\s.*$")
    hits = [i for i, line in enumerate(lines) if pattern.match(line)]
    if len(hits) != 1:
        sys.exit("make_scratch: key %r found %d times in %s" % (key, len(hits), src))
    i = hits[0]
    indent = pattern.match(lines[i]).group(1)
    lines[i] = "%s%s: %s\n" % (indent, key, value)
open(out, "w").write("".join(lines))
EOF
  }
  write_settings "$dir/settings.yaml" "$dir/engines.yaml"
  write_settings "$dir/settings-a.yaml" "$dir/engines.yaml" \
    "candidates-file=$dir/candidates-false.json"
  write_settings "$dir/settings-d.yaml" "$dir/engines.yaml" \
    "candidates-file=$dir/candidates-yellow.json"
  write_settings "$dir/settings-h.yaml" "$dir/engines.yaml" \
    "candidates-file=$dir/candidates-truncate.json"
  write_settings "$dir/settings-no-effort.yaml" "$dir/engines-no-effort.yaml"
  write_settings "$dir/settings-missing-engines.yaml" "$dir/no-such-engines.yaml"
  write_settings "$dir/settings-red-fake-codex.yaml" "$dir/engines.yaml" \
    "codex-review=on" "codex_command=$fake_codex"
  write_settings "$dir/settings-red-no-codex.yaml" "$dir/engines.yaml" \
    "codex-review=on" "codex_command=$dir/no-such-codex"
fi

echo "scratch built: $dir"
g branch --list --format='  %(refname:short) %(objectname:short)'
