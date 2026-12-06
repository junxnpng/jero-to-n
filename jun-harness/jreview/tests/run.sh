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
  local branch="$1" rc=0 folder head
  git -C "$REPO" checkout -q "$branch" || return 1
  head="$(git -C "$REPO" rev-parse HEAD)"
  echo "== find on $branch ($head)"
  (cd "$REPO" && timeout 1200 claude -p "/jreview-find main" --model sonnet \
    --output-format stream-json --verbose --max-budget-usd 5 \
    --allowedTools Skill Agent Read Grep Glob Write Edit \
    "Bash(git *)" "Bash(mkdir *)" "Bash(date *)" "Bash(ls *)" "Bash(cat *)" \
    "Bash(grep *)" "Bash(printf *)" "Bash(echo *)" "Bash(wc *)") \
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
        print("[%s, cost_usd=%s, turns=%s, permission_denials=%s]" % (
            m.get("subtype"), m.get("total_cost_usd"), m.get("num_turns"),
            len(m.get("permission_denials") or [])))
EOF
  sed 's/^/    /' "$OUT/$branch.result.txt"
  [ "$rc" -eq 0 ] || { echo "FAIL: claude exited $rc (see $OUT/$branch.stderr)"; return 1; }
  git -C "$REPO" worktree list > "$OUT/$branch.worktrees.txt"
  if [ "$(wc -l < "$OUT/$branch.worktrees.txt")" -ne 1 ]; then
    echo "FAIL: worktrees left after the run:"; sed 's/^/    /' "$OUT/$branch.worktrees.txt"
    return 1
  fi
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

# Check one run: $1 = branch, $2 = bug | clean. Checks that the subagent read this branch's
# find.md to its end (the role-read line), the shape of every candidates.json row, the
# status line, and the expectation of the branch.
check_run() {
  local branch="$1" kind="$2" line=""
  if [ "$kind" = bug ]; then
    line="$(git -C "$REPO" show "$branch:mathlib/stats.py" | grep -n 'return ordered\[len(ordered) // 2\]' | cut -d: -f1)"
  fi
  python3 - "$OUT/$branch.jsonl" "$OUT/$branch-run" "$SRC/skills/jreview-find/find.md" "$kind" "$line" <<'EOF'
import json, os, re, sys
log, run, role, kind, line = sys.argv[1:6]
fails = []

# 1. The role reached the subagent whole: the main session pointed it at this branch's
#    find.md (not pasted, not another copy) and the subagent wrote the role-read line.
role_real = os.path.realpath(role)
role_text = open(role).read()
agent_prompts, sub_texts = [], []
for raw in open(log):
    try:
        m = json.loads(raw)
    except ValueError:
        continue
    if m.get("type") != "assistant":
        continue
    sub = bool(m.get("parent_tool_use_id"))
    for c in m["message"].get("content", []):
        if c.get("type") == "text" and sub:
            sub_texts.append(c.get("text", ""))
        elif c.get("type") == "tool_use":
            if c["name"] == "Agent" and not sub:
                agent_prompts.append(c["input"].get("prompt", ""))
            elif sub:
                sub_texts.append(json.dumps(c["input"]))
if len(agent_prompts) != 1:
    fails.append("expected one Agent call by the main session, saw %d" % len(agent_prompts))
for p in agent_prompts:
    mo = re.search(r"Read the file (\S+find\.md)", p)
    if not mo:
        fails.append("Agent prompt does not point the subagent at find.md")
    elif os.path.realpath(mo.group(1)) != role_real:
        fails.append("Agent prompt names %s, not this branch's %s" % (mo.group(1), role_real))
    if "## What not to do" in p:
        fails.append("the main session pasted find.md into the prompt")
if not any(re.search(r"role-read: find\b", t) for t in sub_texts):
    fails.append("the subagent never wrote 'role-read: find' (find.md not read to its end)")
if "role-read" not in "".join(role_text.splitlines()[-5:]):
    fails.append("find.md no longer ends with the role-read instruction")

# 2. Shape of every row and the status line.
try:
    rows = json.load(open(os.path.join(run, "candidates.json")))
except (OSError, ValueError) as e:
    rows = None
    fails.append("candidates.json not readable: %s" % e)
if rows is not None:
    if not isinstance(rows, list):
        fails.append("candidates.json is not a list")
        rows = []
    seen = set()
    for i, r in enumerate(rows):
        where = "row %d" % i
        if not isinstance(r, dict):
            fails.append(where + ": not an object"); continue
        print("    %s %s %s:%s %s" % (r.get("candidate"), r.get("order_severity"), r.get("path"), r.get("line"), r.get("claim")))
        c = r.get("candidate")
        if not (isinstance(c, str) and re.fullmatch(r"C[1-9][0-9]*", c)) or c in seen:
            fails.append(where + ": candidate %r not C<n> or repeated" % (c,))
        seen.add(c)
        if r.get("source") != "find":
            fails.append(where + ": source %r" % (r.get("source"),))
        if not (isinstance(r.get("path"), str) and r["path"]):
            fails.append(where + ": path")
        if not (type(r.get("line")) is int and r["line"] >= 1):
            fails.append(where + ": line %r" % (r.get("line"),))
        if r.get("order_severity") not in ("high", "medium", "low"):
            fails.append(where + ": order_severity %r" % (r.get("order_severity"),))
        if not (isinstance(r.get("claim"), str) and r["claim"].strip()):
            fails.append(where + ": claim")
        if "evidence" in r and not isinstance(r["evidence"], str):
            fails.append(where + ": evidence not a string")
        if "outcome" not in r or r["outcome"] is not None:
            fails.append(where + ": outcome must be null")
    try:
        status = open(os.path.join(run, "find-status.txt")).read().strip()
    except OSError:
        status = None
    if status != "find: ok, %d candidates" % len(rows):
        fails.append("find-status.txt is %r, not 'find: ok, %d candidates'" % (status, len(rows)))

    # 3. The expectation of the branch.
    if kind == "bug":
        want = int(line)
        hits = [r for r in rows if isinstance(r, dict) and r.get("path") == "mathlib/stats.py"
                and type(r.get("line")) is int and abs(r["line"] - want) <= 3
                and re.search(r"\beven\b|middle|average", str(r.get("claim", "")), re.I)]
        if hits:
            print("PASS: planted defect found as %s" % ", ".join(r["candidate"] for r in hits))
        else:
            fails.append("planted defect (mathlib/stats.py:%d, even-length median) not in candidates.json" % want)
    else:
        bad = [r for r in rows if not isinstance(r, dict) or r.get("order_severity") != "low"]
        if bad:
            fails.append("claims other than low on clean: %s" % ", ".join(str(r.get("candidate")) for r in bad if isinstance(r, dict)))
        else:
            print("PASS: nothing above low (%d rows)" % len(rows))
for f in fails:
    print("FAIL: " + f)
if fails:
    sys.exit(1)
print("PASS: role read whole from %s; rows and status line well formed" % role_real)
EOF
}

run_find() {
  command -v claude > /dev/null 2>&1 || { echo "FAIL: claude is not on PATH"; return 1; }
  command -v timeout > /dev/null 2>&1 || { echo "FAIL: timeout is not on PATH"; return 1; }
  # A personal skill of the same name wins over the scratch project's link, so the run would
  # test that copy instead of this branch's (read only: nothing under ~/.claude is changed).
  local mine="${HOME:-}/.claude/skills/jreview-find"
  if [ -n "${HOME:-}" ] && { [ -e "$mine" ] || [ -L "$mine" ]; }; then
    local real
    real="$(cd "$mine" 2> /dev/null && pwd -P)" || real="(unreadable)"
    if [ "$real" != "$SRC/skills/jreview-find" ]; then
      echo "FAIL: $mine is installed and points at $real, which would be tested instead of"
      echo "      $SRC/skills/jreview-find. Run this from the checkout it points at, or remove"
      echo "      it first (install.sh --remove jreview-find from that checkout)."
      return 1
    fi
  fi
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
