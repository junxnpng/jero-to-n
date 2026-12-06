#!/usr/bin/env bash
# Tests of harness/jflow: the hooks find the jflow library when installed, and the guard
# blocks a write outside a session's limits.
# Usage: harness/jflow/tests/run.sh   (HOOKS=DIR tests the hooks in DIR, for example an
#                                     installed ~/.claude/hooks; default: a temporary folder of
#                                     links to this feature's hooks, the way install.sh links
#                                     them)
# Never reads the real jflow config: JFLOW_CONFIG points at a test config in a temporary
# folder. Exit codes: 0 pass, 1 fail.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && env pwd -P)"
export PYTHONDONTWRITEBYTECODE=1
T="$(mktemp -d)"  # on its own line: a failure stops the script here
if [ -z "$T" ] || [ ! -d "$T" ]; then echo "mktemp gave no folder" >&2; exit 1; fi
trap 'rm -rf -- "$T"' EXIT
T="$(cd "$T" && env pwd -P)"
if [ -z "${HOOKS:-}" ]; then
  HOOKS="$T/claude/hooks"
  mkdir -p "$HOOKS"
  for f in "$HERE"/hooks/*.py; do ln -s "$f" "$HOOKS/$(basename "$f")"; done
fi
fail=0
ok() { echo "ok   $1"; }
no() { echo "FAIL $1"; fail=1; }

# 1. The library paths resolve from the installed hooks folder, and the ledger library loads.
if out="$(cd "$HOOKS" && python3 -c '
import os, jflow_hooklib as H
assert os.path.isdir(H.LIB), "LIB is no folder: " + H.LIB
assert os.path.isfile(H.JFLOW_BIN), "JFLOW_BIN is no file: " + H.JFLOW_BIN
assert os.path.isfile(H.MD_FORMAT), "MD_FORMAT is no file: " + H.MD_FORMAT
assert H.lib() is not None
' 2>&1)"; then ok "jflow_hooklib finds lib/, bin/jflow, docs/md-format.md and imports jflowledger"
else no "jflow_hooklib library lookup: $out"; fi

# 2. The guard, with a test config and a session marker as jflow_session.py writes one.
mkdir -p "$T/data/run/sessions" "$T/work"
cat > "$T/config.json" <<EOF
{"enabled": true, "data_root": "$T/data", "work_root": "$T", "roles": {}}
EOF
sid="test-session-1"
cat > "$T/data/run/sessions/$sid.json" <<EOF
{"role": "impl", "task": "T1", "plan": "P1", "n": 1, "name": "impl-1", "cwd": "$T/work"}
EOF
guard() {  # $1 = file path written; prints the exit code of jflow_guard.py
  local rc=0
  printf '{"session_id": "%s", "cwd": "%s", "tool_name": "Write", "tool_input": {"file_path": "%s", "content": "x"}}' \
    "$sid" "$T/work" "$1" | JFLOW_CONFIG="$T/config.json" HOME="$T" python3 "$HOOKS/jflow_guard.py" \
    > /dev/null 2>&1 || rc=$?
  echo "$rc"
}
rc="$(guard "$T/elsewhere/file.txt")"
if [ "$rc" = 2 ]; then ok "jflow_guard blocks a write outside the work folder"
else no "jflow_guard on a write outside the work folder: exit $rc, want 2"; fi
rc="$(guard "$T/work/file.txt")"
if [ "$rc" = 0 ]; then ok "jflow_guard lets a write inside the work folder through"
else no "jflow_guard on a write inside the work folder: exit $rc, want 0"; fi
rc="$(guard "$T/data/ledger.jsonl")"
if [ "$rc" = 2 ]; then ok "jflow_guard blocks a write to the ledger"
else no "jflow_guard on a write to the ledger: exit $rc, want 2"; fi
# Without a config the hooks do nothing.
rc=0
printf '{"session_id": "%s", "tool_name": "Write", "tool_input": {"file_path": "/x"}}' "$sid" |
  JFLOW_CONFIG="$T/none.json" HOME="$T" python3 "$HOOKS/jflow_guard.py" > /dev/null 2>&1 || rc=$?
if [ "$rc" = 0 ]; then ok "jflow_guard passes everything without a config"
else no "jflow_guard without a config: exit $rc, want 0"; fi
exit "$fail"
