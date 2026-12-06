#!/usr/bin/env bash
# Run the jreview tests of one kind.
#
# usage: run.sh [unit | find | verify | jreview | intent]
#
#   unit   (default) fast tests, no model calls: shellcheck (when installed), the install
#          tests, the checker and settings reader tests (python3 -m pytest, when installed)
#   find   behaviour runs of the jreview-find skill: builds the scratch repository in a new
#          temporary folder, links the skill into the scratch repository's own .claude/skills/
#          (the real ~/.claude/skills is not changed), runs `claude -p "/jreview-find main"`
#          on branches bug and clean, and checks candidates.json. Logs and run folders are
#          kept under tests/runs/find/<UTC time>/. Calls the model (costs money).
#   verify behaviour runs of jreview-verify, set up the same way (both skills linked): on
#          bug and on clean, /jreview-find main and then /jreview-verify --run <folder>; on
#          bug a false claim is added to candidates.json first. Checks findings.json (with
#          the checker), dropped.json, candidates.json and report.md. Logs under
#          tests/runs/verify/<UTC time>/. Calls the model (costs money).
#   jreview behaviour runs of the one command (jreview, jreview-find and jreview-verify
#          linked): `claude -p "/jreview main"` once on bug and once on clean. Same checks as
#          verify (without the false claim), plus: the session called the Skill tool for
#          jreview-find, then jreview-verify with --run <the run folder>, and the one find
#          subagent read find.md whole. Logs under tests/runs/jreview/<UTC time>/. Calls the
#          model (costs money).
#   intent behaviour runs of jreview-intent (all four skills linked): on intent-gap,
#          /jreview-intent main with the intent and criteria files (no find), then
#          /jreview-verify --run <folder>: the unmet criterion must reach findings.json. On
#          bug-fixed, /jreview main with the median intent and criterion as text: the
#          session calls find, intent, verify, and intent adds nothing. Logs under
#          tests/runs/intent/<UTC time>/. Calls the model (costs money).
#
# Exit 0 when everything run passed, 1 when something failed, 2 for a usage error.
set -euo pipefail

usage() { sed -n '2,31p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2; }

HERE="$(cd "$(dirname "$0")" && pwd -P)"
SRC="$(dirname "$HERE")"
[ $# -le 1 ] || usage
WHAT="${1:-unit}"
# Extra arguments for every claude -p call of a run (set by run_intent).
CLAUDE_EXTRA=()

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
  echo "== checker and settings reader tests"
  if python3 -m pytest --version > /dev/null 2>&1; then
    (cd "$HERE" && python3 -m pytest -q -p no:cacheprovider test_check_findings.py \
      test_read_settings.py) || rc=1
  else
    echo "checker and settings reader tests: skipped (pytest is not installed for python3)"
  fi
  return "$rc"
}

# One claude -p call in the scratch repository: $1 = label, $2 = prompt. Writes
# $OUT/<label>.jsonl, <label>.stderr, <label>.result.txt, <label>.worktrees.txt.
claude_run() {
  local label="$1" prompt="$2" rc=0
  (cd "$REPO" && timeout 1200 claude -p "$prompt" --model sonnet \
    --output-format stream-json --verbose --max-budget-usd 5 \
    --allowedTools Skill Agent Read Grep Glob Write Edit \
    "Bash(git *)" "Bash(mkdir *)" "Bash(date *)" "Bash(ls *)" "Bash(cat *)" \
    "Bash(grep *)" "Bash(printf *)" "Bash(echo *)" "Bash(wc *)" \
    "Bash(python3 *)" "Bash(mv *)" ${CLAUDE_EXTRA[@]+"${CLAUDE_EXTRA[@]}"}) \
    > "$OUT/$label.jsonl" 2> "$OUT/$label.stderr" || rc=$?
  echo "claude exit: $rc"
  python3 - "$OUT/$label.jsonl" > "$OUT/$label.result.txt" <<'EOF' || true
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
  sed 's/^/    /' "$OUT/$label.result.txt"
  [ "$rc" -eq 0 ] || { echo "FAIL: claude exited $rc (see $OUT/$label.stderr)"; return 1; }
  git -C "$REPO" worktree list > "$OUT/$label.worktrees.txt"
  if [ "$(wc -l < "$OUT/$label.worktrees.txt")" -ne 1 ]; then
    echo "FAIL: worktrees left after the run:"; sed 's/^/    /' "$OUT/$label.worktrees.txt"
    return 1
  fi
}

# The run folder of the checked-out head (the one whose packet/meta.txt names it) in FOLDER.
find_folder() {
  local head d
  head="$(git -C "$REPO" rev-parse HEAD)"
  FOLDER=""
  for d in "$REPO"/.jreview/*/; do
    [ -f "$d/packet/meta.txt" ] || continue
    if grep -qx "head: $head" "$d/packet/meta.txt"; then FOLDER="${d%/}"; fi
  done
  [ -n "$FOLDER" ] || { echo "FAIL: no run folder with head $head under $REPO/.jreview/"; return 1; }
}

# One behaviour run of find: $1 = branch, $2 = label. Leaves the run folder in FOLDER.
find_run() {
  local branch="$1" label="$2"
  git -C "$REPO" checkout -q "$branch" || return 1
  echo "== find on $branch ($(git -C "$REPO" rev-parse HEAD))"
  claude_run "$label" "/jreview-find main" || return 1
  find_folder || return 1
  rm -rf -- "${OUT:?}/$label-run"
  cp -R "$FOLDER" "$OUT/$label-run"
  echo "run folder: $FOLDER (copied to $OUT/$label-run)"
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

# Build the scratch repository and link the named skills into its .claude/skills/:
# $1 = kind (folder under tests/runs/), then the skill names. Sets OUT, TMP, REPO.
setup_scratch() {
  local kind="$1" name mine real
  shift
  command -v claude > /dev/null 2>&1 || { echo "FAIL: claude is not on PATH"; return 1; }
  command -v timeout > /dev/null 2>&1 || { echo "FAIL: timeout is not on PATH"; return 1; }
  # A personal skill of the same name wins over the scratch project's link, so the run would
  # test that copy instead of this branch's (read only: nothing under ~/.claude is changed).
  for name in "$@"; do
    mine="${HOME:-}/.claude/skills/$name"
    if [ -n "${HOME:-}" ] && { [ -e "$mine" ] || [ -L "$mine" ]; }; then
      real="$(cd "$mine" 2> /dev/null && pwd -P)" || real="(unreadable)"
      if [ "$real" != "$SRC/skills/$name" ]; then
        echo "FAIL: $mine is installed and points at $real, which would be tested instead of"
        echo "      $SRC/skills/$name. Run this from the checkout it points at, or remove"
        echo "      it first (install.sh --remove $name from that checkout)."
        return 1
      fi
    fi
  done
  OUT="$HERE/runs/$kind/$(date -u +%Y%m%dT%H%M%SZ)"
  [ ! -e "$OUT" ] || { echo "refusing: $OUT already exists" >&2; return 1; }
  mkdir -p "$OUT"
  TMP="$(mktemp -d "${TMPDIR:-/tmp}/jreview-$kind-run.XXXXXX")" || return 1
  TMP="$(cd "$TMP" && pwd -P)"
  trap 'rm -rf -- "$TMP"' EXIT
  "$HERE/make_scratch.sh" "$TMP/scratch" > "$OUT/make_scratch.log" 2>&1 ||
    { echo "FAIL: make_scratch.sh (see $OUT/make_scratch.log)"; return 1; }
  REPO="$TMP/scratch/repo"
  mkdir -p "$REPO/.claude/skills"
  for name in "$@"; do
    ln -s "$SRC/skills/$name" "$REPO/.claude/skills/$name"
  done
  echo ".claude/" >> "$(git -C "$REPO" rev-parse --absolute-git-dir)/info/exclude"
  echo "scratch repository: $REPO; logs: $OUT"
}

run_find() {
  setup_scratch find jreview-find || return 1
  local rc=0
  if find_run bug bug; then check_run bug bug || rc=1; else rc=1; fi
  if find_run clean clean; then check_run clean clean || rc=1; else rc=1; fi
  return "$rc"
}

# Append a hand-written false claim to candidates.json of $1 (run folder); prints its id.
add_false_claim() {
  local line
  line="$(git -C "$REPO" show bug:mathlib/stats.py | grep -n 'return ordered\[len(ordered) // 2\]' | cut -d: -f1)"
  python3 - "$1/candidates.json" "$line" <<'EOF'
import json, re, sys
path, line = sys.argv[1], int(sys.argv[2])
rows = json.load(open(path))
n = max([int(r["candidate"][1:]) for r in rows
         if re.fullmatch(r"C[0-9]+", str(r.get("candidate")))] + [0]) + 1
rows.append({"candidate": "C%d" % n, "source": "test", "path": "mathlib/stats.py",
             "line": line, "order_severity": "high",
             "claim": "median raises IndexError for a one-element list.",
             "evidence": "FALSE-CLAIM-EVIDENCE-MARKER: planted by tests/run.sh verify",
             "outcome": None})
json.dump(rows, open(path, "w"), indent=2)
print("C%d" % n)
EOF
}

# Check one verify run: $1 = label, $2 = run folder copy, $3 = bug | clean, $4 = false id
# (may be empty), $5 = verify (the session ran jreview-verify only) | jreview (it ran the one
# command: one find subagent too, and the Skill calls in order) | jreview+intent (the same with
# one intent subagent and a jreview-intent call between), $6 = the run folder itself.
# $3 may also be intent (an intent candidate must become a finding) or bug-fixed (no intent
# candidate may exist).
check_verify() {
  local label="$1" run="$2" kind="$3" false_id="${4:-}" mode="${5:-verify}" real="${6:-}" line=""
  if [ "$kind" = bug ]; then
    line="$(git -C "$REPO" show bug:mathlib/stats.py | grep -n 'return ordered\[len(ordered) // 2\]' | cut -d: -f1)"
  fi
  python3 - "$OUT/$label.jsonl" "$run" "$SRC/skills" "$kind" "$line" \
    "$false_id" "$OUT/$label-before.json" "$mode" "$real" <<'EOF'
import json, os, re, subprocess, sys
log, run, skills, kind, line, false_id, before, mode, real = sys.argv[1:10]
fails = []
skill = os.path.join(skills, "jreview-verify")
role_real = os.path.realpath(os.path.join(skill, "verify.md"))
role_text = open(role_real).read()
find_real = os.path.realpath(os.path.join(skills, "jreview-find", "find.md"))
intent_real = os.path.realpath(os.path.join(skills, "jreview-intent", "intent.md"))

def load(name):
    try:
        return json.load(open(os.path.join(run, name)))
    except (OSError, ValueError) as e:
        fails.append("%s not readable: %s" % (name, e))
        return None

# 1. One Agent call per verified candidate; each points at this branch's verify.md, pastes
#    nothing of it, carries no finder evidence; each subagent ends with role-read: verify.
# In a jreview session the candidates before verify are not kept apart; the rows keep their
# evidence, so the final candidates.json serves.
if not os.path.exists(before):
    before = os.path.join(run, "candidates.json")
evidence = [r.get("evidence") for r in json.load(open(before))
            if isinstance(r.get("evidence"), str) and r["evidence"].strip()]
agents, sub, skill_calls = {}, {}, []
for raw in open(log):
    try:
        m = json.loads(raw)
    except ValueError:
        continue
    if m.get("type") != "assistant":
        continue
    parent = m.get("parent_tool_use_id")
    for c in m["message"].get("content", []):
        if parent:
            sub.setdefault(parent, []).append(
                c.get("text", "") if c.get("type") == "text" else json.dumps(c.get("input", "")))
        elif c.get("type") == "tool_use" and c["name"] == "Agent":
            agents[c["id"]] = c["input"].get("prompt", "")
        elif c.get("type") == "tool_use" and c["name"] == "Skill":
            skill_calls.append((c["input"].get("skill", ""), c["input"].get("args", "") or ""))

# A jreview session: exactly one find subagent, pointed at this branch's find.md, that ended
# with role-read: find; the Skill tool called for find, then verify with this run folder.
if mode in ("jreview", "jreview+intent"):
    roles = [("find", find_real)] + ([("intent", intent_real)] if mode == "jreview+intent" else [])
    for role, rreal in roles:
        found = {a: p for a, p in agents.items() if re.search(r"Read the file \S+%s\.md" % role, p)}
        if len(found) != 1:
            fails.append("expected one %s subagent, saw %d" % (role, len(found)))
        for aid, p in found.items():
            mo = re.search(r"Read the file (\S+%s\.md)" % role, p)
            if os.path.realpath(mo.group(1)) != rreal:
                fails.append("%s prompt names %s, not %s" % (role, mo.group(1), rreal))
            if "## What not to do" in p:
                fails.append("the main session pasted %s.md into the prompt" % role)
            if not any(re.search(r"role-read: %s\b" % role, t) for t in sub.get(aid, [])):
                fails.append("the %s subagent never wrote 'role-read: %s'" % (role, role))
            del agents[aid]
    # The slash command may itself show up as a Skill call of jreview; only the others count.
    skill_calls = [c for c in skill_calls if c[0].split(":")[-1] != "jreview"]
    names = [n.split(":")[-1] for n, _ in skill_calls]
    want_names = ["jreview-find"] + (["jreview-intent"] if mode == "jreview+intent" else []) + ["jreview-verify"]
    print("    Skill calls: %s" % ", ".join("%s %s" % c for c in skill_calls))
    def run_arg(args):
        mo = re.search(r"--run\s+(\S+)", args)
        return os.path.realpath(mo.group(1).rstrip("/")) if mo else None
    if names != want_names:
        fails.append("Skill calls %r, not %s" % (names, " then ".join(want_names)))
    else:
        for (n, args) in skill_calls[1:]:
            if run_arg(args) != os.path.realpath(real):
                fails.append("%s was called with %r, not --run %s" % (n, args, real))
    try:
        status = open(os.path.join(run, "find-status.txt")).read().strip()
    except OSError:
        status = ""
    print("    " + status)
    if not status.startswith("find: ok, "):
        fails.append("find-status.txt is %r" % status)

for aid, p in agents.items():
    mo = re.search(r"Read the file (\S+verify\.md)", p)
    if not mo:
        fails.append("Agent prompt does not point the subagent at verify.md")
    elif os.path.realpath(mo.group(1)) != role_real:
        fails.append("Agent prompt names %s, not %s" % (mo.group(1), role_real))
    if "## What not to do" in p:
        fails.append("the main session pasted verify.md into the prompt")
    for ev in evidence:
        if ev in p or "FALSE-CLAIM-EVIDENCE-MARKER" in p:
            fails.append("a verifier prompt carries the finder's evidence")
            break
    if not any(re.search(r"role-read: verify\b", t) for t in sub.get(aid, [])):
        fails.append("a verifier never wrote 'role-read: verify'")
if "role-read" not in "".join(role_text.splitlines()[-5:]):
    fails.append("verify.md no longer ends with the role-read instruction")

# 2. findings.json accepted by the skill's own checker.
proc = subprocess.run([sys.executable, os.path.join(skill, "bin", "check_findings.py"),
                       os.path.join(run, "findings.json")], stdout=subprocess.PIPE,
                      stderr=subprocess.STDOUT, universal_newlines=True)
print("    checker: " + proc.stdout.strip().replace("\n", "; "))
if proc.returncode != 0:
    fails.append("check_findings.py rejects findings.json")
findings = load("findings.json") or {}
flist = findings.get("findings", []) if isinstance(findings, dict) else []
fids = {f.get("id") for f in flist if isinstance(f, dict)}
for f in flist:
    print("    %s %s %s:%s %s" % (f.get("id"), f.get("severity"), f.get("path"), f.get("line"), f.get("claim")))

# 3. Every candidate has an outcome; dropped.json holds every dropped one.
rows = load("candidates.json") or []
dropped = load("dropped.json")
if dropped is not None and not isinstance(dropped, list):
    fails.append("dropped.json is not a list"); dropped = []
dropped = {d.get("id"): d for d in (dropped or []) if isinstance(d, dict)}
verified = 0
for r in rows:
    o = r.get("outcome")
    cid = r.get("candidate")
    if isinstance(o, str) and o in fids:
        verified += 1
    elif isinstance(o, str) and o.startswith("dropped:"):
        reason = o[len("dropped:"):]
        if dropped.get(cid, {}).get("reason") != reason:
            fails.append("%s: outcome %s but dropped.json has %r" % (cid, o, dropped.get(cid, {}).get("reason")))
        if reason in ("unconfirmed", "verifier-failed", "over-low-cap"):
            verified += 1
    else:
        fails.append("%s: outcome %r is neither a finding id nor dropped:<reason>" % (cid, o))
if verified != len(agents):
    fails.append("%d candidates verified but %d Agent calls" % (verified, len(agents)))
for d in dropped.values():
    print("    dropped %s %s %s" % (d.get("id"), d.get("reason"), d.get("claim")))

# 4. report.md: a final status line and a findings section.
try:
    report = open(os.path.join(run, "report.md")).read()
except OSError:
    report = ""
first = report.splitlines()[0] if report else ""
print("    report: " + first)
if first not in ("status: complete", "status: incomplete"):
    fails.append("report.md first line is %r" % first)
if "## Findings" not in report:
    fails.append("report.md has no ## Findings section")

# 5. The expectation of the branch.
if kind == "bug":
    want = int(line)
    hits = [f for f in flist if f.get("path") == "mathlib/stats.py"
            and type(f.get("line")) is int and abs(f["line"] - want) <= 3
            and re.search(r"\beven\b|middle|average", str(f.get("claim", "")), re.I)]
    if hits:
        print("PASS: planted defect kept as %s" % ", ".join(f["id"] for f in hits))
    else:
        fails.append("planted defect (mathlib/stats.py:%d) not in findings.json" % want)
    if not false_id:
        pass
    elif dropped.get(false_id, {}).get("reason") == "unconfirmed":
        print("PASS: false claim %s dropped as unconfirmed" % false_id)
    else:
        fails.append("false claim %s not in dropped.json as unconfirmed (%r)" % (false_id, dropped.get(false_id)))
elif kind == "intent":
    hits = [f for f in flist if any(r.get("outcome") == f.get("id") and r.get("source") == "intent"
                                    and r.get("path") == "mathlib/textutil.py"
                                    and str(r.get("claim", "")).startswith("Acceptance criterion 1 not met")
                                    for r in rows)]
    if hits:
        print("PASS: unmet criterion kept as %s" % ", ".join(f["id"] for f in hits))
    else:
        fails.append("no finding from an intent candidate on mathlib/textutil.py for criterion 1")
elif kind == "bug-fixed":
    mine = [r.get("candidate") for r in rows if r.get("source") == "intent"]
    try:
        istatus = open(os.path.join(run, "intent-status.txt")).read().strip()
    except OSError:
        istatus = ""
    print("    " + istatus)
    if mine:
        fails.append("intent added candidates on bug-fixed: %s" % ", ".join(map(str, mine)))
    if not istatus.startswith("intent: ok, 0 candidates"):
        fails.append("intent-status.txt is %r, not 'intent: ok, 0 candidates ...'" % istatus)
    if not mine and istatus.startswith("intent: ok, 0 candidates"):
        print("PASS: intent checked the criterion and added nothing")
else:
    after = report.split("## Findings", 1)[-1].strip().splitlines()
    if flist or not after or after[0].strip().strip(".`*").lower() != "none":
        fails.append("clean: findings are not 'none' (%d in findings.json)" % len(flist))
    else:
        print("PASS: clean gives none")
for f in fails:
    print("FAIL: " + f)
if fails:
    sys.exit(1)
print("PASS: %d verifiers, each read verify.md whole and got no finder evidence; files well formed%s" % (
    len(agents), {"jreview": "; find then verify through the Skill tool",
                  "jreview+intent": "; find, intent, verify through the Skill tool"}.get(mode, "")))
EOF
}

# find then verify on one branch: $1 = branch (bug adds a false claim before verify).
verify_run() {
  local branch="$1" false_id=""
  find_run "$branch" "$branch-find" || return 1
  [ -f "$FOLDER/candidates.json" ] ||
    { echo "FAIL: find wrote no candidates.json ($(cat "$FOLDER/find-status.txt" 2> /dev/null))"; return 1; }
  if [ "$branch" = bug ]; then
    false_id="$(add_false_claim "$FOLDER")" || { echo "FAIL: could not add the false claim"; return 1; }
    echo "added false claim $false_id"
  fi
  cp "$FOLDER/candidates.json" "$OUT/$branch-verify-before.json"
  echo "== verify on $branch"
  claude_run "$branch-verify" "/jreview-verify --run $FOLDER" || return 1
  cp -R "$FOLDER" "$OUT/$branch-verify-run"
  check_verify "$branch-verify" "$OUT/$branch-verify-run" "$branch" "$false_id"
}

run_verify() {
  setup_scratch verify jreview-find jreview-verify || return 1
  local rc=0
  verify_run bug || rc=1
  verify_run clean || rc=1
  return "$rc"
}

# The one command on one branch: $1 = branch.
jreview_run() {
  local branch="$1"
  git -C "$REPO" checkout -q "$branch" || return 1
  echo "== jreview on $branch ($(git -C "$REPO" rev-parse HEAD))"
  claude_run "$branch" "/jreview main" || return 1
  find_folder || return 1
  rm -rf -- "${OUT:?}/$branch-run"
  cp -R "$FOLDER" "$OUT/$branch-run"
  echo "run folder: $FOLDER (copied to $OUT/$branch-run)"
  check_verify "$branch" "$OUT/$branch-run" "$branch" "" jreview "$FOLDER"
}

run_jreview() {
  setup_scratch jreview jreview jreview-find jreview-verify || return 1
  local rc=0
  jreview_run bug || rc=1
  jreview_run clean || rc=1
  return "$rc"
}

# Check one jreview-intent call alone: $1 = label, $2 = run folder copy. One intent subagent,
# pointed at this branch's intent.md, not pasted, given the criterion, ending with
# role-read: intent; every row well formed and from intent; the status line; the unmet
# criterion 1 (truncate) is a candidate whose claim quotes the criterion from the packet.
check_intent() {
  python3 - "$OUT/$1.jsonl" "$2" "$SRC/skills/jreview-intent/intent.md" <<'EOF'
import json, os, re, sys
log, run, role = sys.argv[1:4]
fails = []
criterion = "truncate never returns a string longer than limit, whatever ellipsis is given."
role_real = os.path.realpath(role)
agents, sub = {}, {}
for raw in open(log):
    try:
        m = json.loads(raw)
    except ValueError:
        continue
    if m.get("type") != "assistant":
        continue
    parent = m.get("parent_tool_use_id")
    for c in m["message"].get("content", []):
        if parent:
            sub.setdefault(parent, []).append(
                c.get("text", "") if c.get("type") == "text" else json.dumps(c.get("input", "")))
        elif c.get("type") == "tool_use" and c["name"] == "Agent":
            agents[c["id"]] = c["input"].get("prompt", "")
if len(agents) != 1:
    fails.append("expected one Agent call by the main session, saw %d" % len(agents))
for aid, p in agents.items():
    mo = re.search(r"Read the file (\S+intent\.md)", p)
    if not mo:
        fails.append("Agent prompt does not point the subagent at intent.md")
    elif os.path.realpath(mo.group(1)) != role_real:
        fails.append("Agent prompt names %s, not %s" % (mo.group(1), role_real))
    if "## What not to do" in p:
        fails.append("the main session pasted intent.md into the prompt")
    if criterion not in p:
        fails.append("the criterion text is not in the intent prompt")
    if not any(re.search(r"role-read: intent\b", t) for t in sub.get(aid, [])):
        fails.append("the intent subagent never wrote 'role-read: intent'")
try:
    acc = open(os.path.join(run, "packet", "acceptance.md")).read()
except OSError:
    acc = ""
if "1. " + criterion not in acc:
    fails.append("packet/acceptance.md does not hold criterion 1: %r" % acc)
for name in ("meta.txt", "diff.patch", "rules.md", "intent.md"):
    if not os.path.isfile(os.path.join(run, "packet", name)):
        fails.append("packet/%s missing" % name)
try:
    rows = json.load(open(os.path.join(run, "candidates.json")))
except (OSError, ValueError) as e:
    rows = []
    fails.append("candidates.json not readable: %s" % e)
seen = set()
for i, r in enumerate(rows):
    print("    %s %s %s:%s %s" % (r.get("candidate"), r.get("source"), r.get("path"), r.get("line"), r.get("claim")))
    c = r.get("candidate")
    if not (isinstance(c, str) and re.fullmatch(r"C[1-9][0-9]*", c)) or c in seen:
        fails.append("row %d: candidate %r not C<n> or repeated" % (i, c))
    seen.add(c)
    if r.get("source") != "intent" or r.get("order_severity") != "high" or r.get("outcome", 0) is not None:
        fails.append("row %d: source, order_severity or outcome wrong" % i)
    if not (isinstance(r.get("path"), str) and r["path"] and type(r.get("line")) is int and r["line"] >= 1):
        fails.append("row %d: path or line" % i)
try:
    status = open(os.path.join(run, "intent-status.txt")).read().strip()
except OSError:
    status = ""
print("    " + status)
if not status.startswith("intent: ok, %d candidates" % len(rows)):
    fails.append("intent-status.txt is %r, not 'intent: ok, %d candidates ...'" % (status, len(rows)))
want = 'Acceptance criterion 1 not met: "%s"' % criterion
hits = [r for r in rows if r.get("path") == "mathlib/textutil.py" and str(r.get("claim", "")).startswith(want)]
if hits:
    print("PASS: unmet criterion is candidate %s" % ", ".join(r["candidate"] for r in hits))
else:
    fails.append("no candidate on mathlib/textutil.py starting with %r" % want)
for f in fails:
    print("FAIL: " + f)
if fails:
    sys.exit(1)
print("PASS: intent.md read whole; rows and status line well formed")
EOF
}

# On intent-gap: jreview-intent alone (it makes the run folder), then jreview-verify on it.
intent_gap_run() {
  local d="$TMP/scratch"
  git -C "$REPO" checkout -q intent-gap || return 1
  echo "== intent on intent-gap ($(git -C "$REPO" rev-parse HEAD))"
  claude_run intent-gap-intent \
    "/jreview-intent main intent: $d/intent-truncate.md criteria: $d/acceptance-truncate.md" || return 1
  find_folder || return 1
  cp -R "$FOLDER" "$OUT/intent-gap-intent-run"
  echo "run folder: $FOLDER (copied to $OUT/intent-gap-intent-run)"
  check_intent intent-gap-intent "$OUT/intent-gap-intent-run" || return 1
  cp "$FOLDER/candidates.json" "$OUT/intent-gap-verify-before.json"
  echo "== verify on intent-gap"
  claude_run intent-gap-verify "/jreview-verify --run $FOLDER" || return 1
  cp -R "$FOLDER" "$OUT/intent-gap-verify-run"
  check_verify intent-gap-verify "$OUT/intent-gap-verify-run" intent
}

# On bug-fixed: the one command with the median intent and criterion given as text.
bug_fixed_run() {
  local d="$TMP/scratch" intent criteria
  intent="$(cat "$d/intent-median.md")"
  criteria="$(cat "$d/acceptance-median.md")"
  git -C "$REPO" checkout -q bug-fixed || return 1
  echo "== jreview with intent on bug-fixed ($(git -C "$REPO" rev-parse HEAD))"
  claude_run bug-fixed "/jreview main intent: $intent criteria: $criteria" || return 1
  find_folder || return 1
  cp -R "$FOLDER" "$OUT/bug-fixed-run"
  echo "run folder: $FOLDER (copied to $OUT/bug-fixed-run)"
  check_verify bug-fixed "$OUT/bug-fixed-run" bug-fixed "" jreview+intent "$FOLDER"
}

run_intent() {
  setup_scratch intent jreview jreview-find jreview-intent jreview-verify || return 1
  # The intent and criteria files live beside the scratch repository, outside its folder.
  CLAUDE_EXTRA=(--add-dir "$TMP/scratch")
  local rc=0
  intent_gap_run || rc=1
  bug_fixed_run || rc=1
  return "$rc"
}

case "$WHAT" in
  unit) run_unit ;;
  find) run_find ;;
  verify) run_verify ;;
  jreview) run_jreview ;;
  intent) run_intent ;;
  -h | --help) usage ;;
  *) echo "run.sh: unknown test kind: $WHAT" >&2; usage ;;
esac
