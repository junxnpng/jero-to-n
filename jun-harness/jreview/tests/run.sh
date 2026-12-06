#!/usr/bin/env bash
# Run the jreview tests of one kind.
#
# usage: run.sh [unit | find]
#
#   unit   (default) fast tests, no model calls: shellcheck (when installed), the install
#          tests, the checker tests (python3 -m pytest, when installed)
#   find   behaviour runs of the jreview-find skill: builds the scratch repository in a new
#          temporary folder, links the skill into the scratch repository's own .claude/skills/
#          (the real ~/.claude/skills is not changed), runs `claude -p "/jreview-find main"`
#          on branches bug and clean, and checks candidates.json. Logs and run folders are
#          kept under tests/runs/find/<UTC time>/. Calls the model (costs money).
#
# Exit 0 when everything run passed, 1 when something failed, 2 for a usage error.
set -euo pipefail

usage() { sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2; }

HERE="$(cd "$(dirname "$0")" && pwd -P)"
SRC="$(dirname "$HERE")"
[ $# -le 1 ] || usage
WHAT="${1:-unit}"

run_unit() {
  local rc=0
  echo "== shellcheck"
  if command -v shellcheck > /dev/null 2>&1; then
    if (cd "$SRC" && shellcheck -x -S style install.sh tests/run.sh tests/test_install.sh \
      tests/make_scratch.sh); then
      echo "shellcheck: 0 findings"
    else
      echo "shellcheck: FAILED"; rc=1
    fi
  else
    echo "shellcheck: skipped (not installed)"
  fi
  echo "== install tests"
  bash "$HERE/test_install.sh" || rc=1
  echo "== checker tests"
  if python3 -m pytest --version > /dev/null 2>&1; then
    (cd "$HERE" && python3 -m pytest -q -p no:cacheprovider test_check_findings.py) || rc=1
  else
    echo "checker tests: skipped (pytest is not installed for python3)"
  fi
  return "$rc"
}

# One behaviour run: $1 = branch. Writes $OUT/<branch>.jsonl, <branch>.result.txt, <branch>-run/.
find_run() {
  local branch="$1" rc=0 folder
  git -C "$REPO" checkout -q "$branch" || return 1
  local head
  head="$(git -C "$REPO" rev-parse HEAD)"
  echo "== find on $branch ($head)"
  (cd "$REPO" && timeout 1200 claude -p "/jreview-find main" --model sonnet \
    --output-format stream-json --verbose --max-budget-usd 5 \
    --allowedTools Skill Agent Read Grep Glob Write Edit \
    "Bash(git *)" "Bash(mkdir *)" "Bash(date *)" "Bash(ls *)" "Bash(cat *)") \
    > "$OUT/$branch.jsonl" 2> "$OUT/$branch.stderr" || rc=$?
  echo "claude exit: $rc"
  python3 - "$OUT/$branch.jsonl" > "$OUT/$branch.result.txt" <<'EOF' || true
import json, sys
for line in open(sys.argv[1]):
    try:
        m = json.loads(line)
    except ValueError:
        continue
    if m.get("type") == "result":
        print(m.get("result", ""))
        print("[%s, cost_usd=%s, turns=%s]" % (m.get("subtype"), m.get("total_cost_usd"), m.get("num_turns")))
EOF
  sed 's/^/    /' "$OUT/$branch.result.txt"
  git -C "$REPO" worktree list > "$OUT/$branch.worktrees.txt"
  # The run folder of this head: the one whose packet/meta.txt names it.
  folder=""
  for d in "$REPO"/.jreview/*/; do
    [ -f "$d/packet/meta.txt" ] || continue
    if grep -qx "head: $head" "$d/packet/meta.txt"; then folder="${d%/}"; fi
  done
  if [ -z "$folder" ]; then
    echo "FAIL: no run folder with head $head under $REPO/.jreview/"
    return 1
  fi
  cp -R "$folder" "$OUT/$branch-run"
  echo "run folder: $folder (copied to $OUT/$branch-run)"
}

# Check one copied run folder: $1 = branch, $2 = bug | clean.
check_run() {
  local branch="$1" kind="$2" line=""
  if [ "$kind" = bug ]; then
    line="$(git -C "$REPO" show "$branch:mathlib/stats.py" | grep -n 'return ordered\[len(ordered) // 2\]' | cut -d: -f1)"
  fi
  python3 - "$OUT/$branch-run/candidates.json" "$kind" "$line" <<'EOF'
import json, re, sys
path, kind, line = sys.argv[1], sys.argv[2], sys.argv[3]
try:
    rows = json.load(open(path))
except (OSError, ValueError) as e:
    sys.exit("FAIL: candidates.json not readable: %s" % e)
if not isinstance(rows, list):
    sys.exit("FAIL: candidates.json is not a list")
for r in rows:
    print("    %s %s %s:%s %s" % (r.get("candidate"), r.get("order_severity"), r.get("path"), r.get("line"), r.get("claim")))
if kind == "bug":
    want = int(line)
    hits = [r for r in rows if r.get("path") == "mathlib/stats.py"
            and isinstance(r.get("line"), int) and abs(r["line"] - want) <= 3
            and re.search(r"even|middle|median", str(r.get("claim", "")), re.I)]
    if not hits:
        sys.exit("FAIL: planted defect (mathlib/stats.py:%d, even-length median) not in candidates.json" % want)
    print("PASS: planted defect found as %s" % ", ".join(r["candidate"] for r in hits))
else:
    bad = [r for r in rows if r.get("order_severity") in ("high", "medium")]
    if bad:
        sys.exit("FAIL: high or medium claims on clean: %s" % ", ".join(str(r.get("candidate")) for r in bad))
    print("PASS: no high or medium claim (%d rows)" % len(rows))
EOF
}

run_find() {
  command -v claude > /dev/null 2>&1 || { echo "FAIL: claude is not on PATH"; return 1; }
  OUT="$HERE/runs/find/$(date -u +%Y%m%dT%H%M%SZ)"
  [ ! -e "$OUT" ] || { echo "refusing: $OUT already exists" >&2; return 1; }
  mkdir -p "$OUT"
  TMP="$(mktemp -d "${TMPDIR:-/tmp}/jreview-find-run.XXXXXX")" || return 1
  TMP="$(cd "$TMP" && pwd -P)"
  trap 'rm -rf -- "$TMP"' EXIT
  "$HERE/make_scratch.sh" "$TMP/scratch" > "$OUT/make_scratch.log" 2>&1 ||
    { echo "FAIL: make_scratch.sh (see $OUT/make_scratch.log)"; return 1; }
  REPO="$TMP/scratch/repo"
  mkdir -p "$REPO/.claude/skills"
  ln -s "$SRC/skills/jreview-find" "$REPO/.claude/skills/jreview-find"
  echo ".claude/" >> "$(git -C "$REPO" rev-parse --absolute-git-dir)/info/exclude"
  echo "scratch repository: $REPO; logs: $OUT"
  local rc=0
  if find_run bug; then check_run bug bug || rc=1; else rc=1; fi
  if find_run clean; then check_run clean clean || rc=1; else rc=1; fi
  return "$rc"
}

case "$WHAT" in
  unit) run_unit ;;
  find) run_find ;;
  -h | --help) usage ;;
  *) echo "run.sh: unknown test kind: $WHAT" >&2; usage ;;
esac
