#!/usr/bin/env bash
# Temporary (restructure pull requests 1-2): each folder copied into the new layout still
# equals its old source, apart from the differences listed below. Removed in pull request 3
# with the old folders. Reads this repository only.
# Usage: tests/test_migration.sh
set -euo pipefail
# shellcheck source=tests/lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
cd "$LIB_REPO"

# compare OLD NEW [EXTRA...]: the same source files (git would commit them) with the same
# content and exec bit; EXTRA names files only the new folder has.
compare() {
  python3 - "$LIB_REPO" "$@" <<'PYEOF'
import os, sys
sys.path.insert(0, os.path.join(sys.argv[1], "tools"))
import features, srcfiles
repo, old, new, extra = sys.argv[1], sys.argv[2], sys.argv[3], set(sys.argv[4:])
def files(d):
    out = {}
    for f in srcfiles.list_files(repo, [d]):
        rel = f[len(d) + 1:]
        if not features.is_junk(rel):
            out[rel] = os.path.join(repo, f)
    return out
a, b = files(old), files(new)
probs = [f"only in {old}: {r}" for r in sorted(set(a) - set(b))]
probs += [f"only in {new}: {r}" for r in sorted(set(b) - set(a) - extra)]
probs += [f"listed extra but missing: {new}/{r}" for r in sorted(extra - set(b))]
for r in sorted(set(a) & set(b)):
    pa, pb = a[r], b[r]
    if open(pa, "rb").read() != open(pb, "rb").read():
        probs.append(f"content differs: {r}")
    elif (os.stat(pa).st_mode & 0o111 != 0) != (os.stat(pb).st_mode & 0o111 != 0):
        probs.append(f"exec bit differs: {r}")
for p in probs:
    print(p)
sys.exit(1 if probs else 0)
PYEOF
}
case_compare() {  # $1 = test name, then compare's arguments
  local n="$1"; shift
  run compare "$@"
  if [ "$RC" -eq 0 ]; then ok "$n"; else no "$n"; fi
}
same_file() {  # $1 = old, $2 = new
  local n="$2 equals $1"
  if cmp -s "$1" "$2" && { [ -x "$1" ] && [ -x "$2" ] || { [ ! -x "$1" ] && [ ! -x "$2" ]; }; }; then ok "$n"
  else OUT=""; no "$n"; fi
}

# --- harness/core ------------------------------------------------------------------------
same_file jun-harness/AGENTS.md harness/core/AGENTS.md
same_file jun-harness/claude/hooks/secret_guard.py harness/core/hooks/secret_guard.py
same_file jun-harness/claude/hooks/git_push_guard.py harness/core/hooks/git_push_guard.py
same_file jun-harness/claude/rules/scripts.md harness/core/rules/scripts.md
for f in statusline-command.sh statusline.conf ccusage-cache.sh; do
  same_file "jun-harness/claude/$f" "harness/core/files/$f"
done
n="harness/core/settings.json is jun-harness/claude/settings.json without the jflow hooks"
run python3 - <<'PYEOF'
import json
s = json.load(open("jun-harness/claude/settings.json"))
pre = s["hooks"]["PreToolUse"]
assert "jflow_guard.py" in json.dumps(pre[2]), "third PreToolUse item is not the jflow guard"
del pre[2]
for k in ("SessionStart", "Stop", "UserPromptSubmit", "StopFailure"):
    del s["hooks"][k]
core = json.load(open("harness/core/settings.json"))
assert s == core, "differs"
assert "jflow" not in json.dumps(core)
PYEOF
if [ "$RC" -eq 0 ]; then ok "$n"; else no "$n"; fi
n="harness/core holds only the copied files, feature.toml and tests/run.sh"
got="$(cd harness/core && git ls-files --cached --others --exclude-standard | LC_ALL=C sort | tr '\n' ' ')"
want="AGENTS.md feature.toml files/ccusage-cache.sh files/statusline-command.sh files/statusline.conf hooks/git_push_guard.py hooks/secret_guard.py rules/scripts.md settings.json tests/run.sh "
if [ "$got" = "$want" ]; then ok "$n"; else OUT="got: $got"; no "$n"; fi

# --- skills ------------------------------------------------------------------------------
for s in unslop tdd correct technical-writing; do
  case_compare "skill/$s equals jun-skills/$s (+ feature.toml, README.md, LICENSE)" \
    "jun-skills/$s" "skill/$s" feature.toml README.md LICENSE
  same_file jun-skills/THIRD_PARTY/pstack-LICENSE "skill/$s/LICENSE"
done
case_compare "skill/spec-interview equals jun-skills/spec-interview (+ feature.toml, README.md, LICENSE)" \
  jun-skills/spec-interview skill/spec-interview feature.toml README.md LICENSE
same_file jun-skills/THIRD_PARTY/mattpocock-LICENSE skill/spec-interview/LICENSE
for s in outlining-talks drawing-diagrams building-decks reviewing-slides; do
  case_compare "skill/$s equals jun-skills/making-slides/skills/$s (+ feature.toml)" \
    "jun-skills/making-slides/skills/$s" "skill/$s" feature.toml
done
n="skill/making-slides equals jun-skills/making-slides without skills/ (+ feature.toml, README.md, tests/run.sh)"
run compare jun-skills/making-slides skill/making-slides feature.toml README.md tests/run.sh
# The four sub-skills are the only files of the old folder that are not in the new one.
missing="$(printf '%s\n' "$OUT" | grep -v '^only in jun-skills/making-slides: skills/' || true)"
if [ "$RC" -eq 1 ] && [ -z "$missing" ] && [ "$(printf '%s\n' "$OUT" | grep -c '^only in')" -eq 8 ]; then ok "$n"
else no "$n"; fi

finish
