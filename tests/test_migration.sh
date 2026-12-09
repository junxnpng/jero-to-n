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
# content and exec bit; EXTRA names files only the new folder has, or, written ~<path>, a file
# both have whose content was changed on purpose (it must differ, so the list stays current).
compare() {
  python3 - "$LIB_REPO" "$@" <<'PYEOF'
import os, sys
sys.path.insert(0, os.path.join(sys.argv[1], "tools"))
import features, srcfiles
repo, old, new = sys.argv[1], sys.argv[2], sys.argv[3]
extra = {x for x in sys.argv[4:] if not x.startswith("~")}
changed = {x[1:] for x in sys.argv[4:] if x.startswith("~")}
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
probs += [f"listed as changed but missing: {r}" for r in sorted(changed - (set(a) & set(b)))]
for r in sorted(set(a) & set(b)):
    pa, pb = a[r], b[r]
    same = open(pa, "rb").read() == open(pb, "rb").read()
    if r in changed:
        if same:
            probs.append(f"listed as changed but equal: {r}")
    elif not same:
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

# --- harness/jflow -----------------------------------------------------------------------
case_compare "harness/jflow/agents equals jun-harness/claude/agents" \
  jun-harness/claude/agents harness/jflow/agents
case_compare "harness/jflow/files/jflow equals jun-harness/claude/jflow" \
  jun-harness/claude/jflow harness/jflow/files/jflow
for f in jflow_guard.py jflow_prompt.py jflow_session.py jflow_stop.py jflow_stopfail.py; do
  same_file "jun-harness/claude/hooks/$f" "harness/jflow/hooks/$f"
done
n="harness/jflow/hooks/jflow_hooklib.py differs from its source only in the jflow folder lookup"
run python3 - <<'PYEOF'
old = open("jun-harness/claude/hooks/jflow_hooklib.py").read()
new = open("harness/jflow/hooks/jflow_hooklib.py").read()
a = old.split('LIB = os.path.normpath(os.path.join(HERE, "..", "jflow", "lib"))\n', 1)
b = new.split('# The jflow folder beside hooks/', 1)
assert len(a) == 2 and len(b) == 2, "lookup block not found"
assert a[0] == b[0], "text before the lookup differs"
tail_old = a[1].split("\n", 2)[2]  # after the JFLOW_BIN and MD_FORMAT lines
tail_new = b[1].split('MD_FORMAT = os.path.join(JFLOW_DIR, "docs", "md-format.md")\n', 1)[1]
assert tail_old == tail_new, "text after the lookup differs"
PYEOF
if [ "$RC" -eq 0 ]; then ok "$n"; else no "$n"; fi
n="harness/core and harness/jflow settings.json merged in list order equal jun-harness/claude/settings.json"
run python3 - "$LIB_REPO" <<'PYEOF'
import json, os, sys
sys.path.insert(0, os.path.join(sys.argv[1], "tools"))
import settings_merge
frags = [(f, json.load(open(f + "/settings.json"))) for f in ("harness/core", "harness/jflow")]
merged = settings_merge.merge_fragments(frags)
old = json.load(open("jun-harness/claude/settings.json"))
assert json.dumps(merged) == json.dumps(old), "differs (content or key order)"
PYEOF
if [ "$RC" -eq 0 ]; then ok "$n"; else no "$n"; fi
n="harness/jflow holds only the copied files, settings.json, feature.toml, README.md and tests/run.sh"
got="$(cd harness/jflow && git ls-files --cached --others --exclude-standard | grep -v '^agents/\|^files/jflow/' | LC_ALL=C sort | tr '\n' ' ')"
want="README.md feature.toml hooks/jflow_guard.py hooks/jflow_hooklib.py hooks/jflow_prompt.py hooks/jflow_session.py hooks/jflow_stop.py hooks/jflow_stopfail.py settings.json tests/run.sh "
if [ "$got" = "$want" ]; then ok "$n"; else OUT="got: $got"; no "$n"; fi

# --- jreview (moved, not copied: no old-layout source is left to compare with) -----------
n="jun-harness/jreview is gone from git (moved to skill/jreview* and harness/jreview)"
got="$(git ls-files jun-harness/jreview | head -3)"
if [ -z "$got" ]; then ok "$n"; else OUT="still tracked: $got"; no "$n"; fi
for s in jreview jreview-find jreview-intent jreview-sources jreview-verify; do
  n="skill/$s has feature.toml and a SKILL.md named $s"
  if [ -f "skill/$s/feature.toml" ] && grep -q "^name: $s\$" "skill/$s/SKILL.md"; then ok "$n"
  else OUT=""; no "$n"; fi
done
n="harness/jreview holds only README.md, feature.toml, docs/ and tests/"
got="$(cd harness/jreview && git ls-files --cached --others --exclude-standard | cut -d/ -f1 | LC_ALL=C sort -u | tr '\n' ' ')"
if [ "$got" = "README.md docs feature.toml tests " ]; then ok "$n"; else OUT="got: $got"; no "$n"; fi

# --- skills ------------------------------------------------------------------------------
for s in unslop tdd correct technical-writing; do
  case_compare "skill/$s equals jun-skills/$s (+ feature.toml, README.md, LICENSE)" \
    "jun-skills/$s" "skill/$s" feature.toml README.md LICENSE
  same_file jun-skills/THIRD_PARTY/pstack-LICENSE "skill/$s/LICENSE"
done
# SKILL.md: the license notice names LICENSE in its folder (pull request 2).
case_compare "skill/spec-interview equals jun-skills/spec-interview (+ feature.toml, README.md, LICENSE; SKILL.md changed)" \
  jun-skills/spec-interview skill/spec-interview feature.toml README.md LICENSE "~SKILL.md"
same_file jun-skills/THIRD_PARTY/mattpocock-LICENSE skill/spec-interview/LICENSE
# Pull request 2: <bundle> is the installed making-slides skill, not <this dir>/../.., and the
# sample-profile script is named under <bundle> (choice 13).
case_compare "skill/outlining-talks equals jun-skills/making-slides/skills/outlining-talks (+ feature.toml)" \
  jun-skills/making-slides/skills/outlining-talks skill/outlining-talks feature.toml
for s in drawing-diagrams reviewing-slides; do
  case_compare "skill/$s equals jun-skills/making-slides/skills/$s (+ feature.toml; SKILL.md changed)" \
    "jun-skills/making-slides/skills/$s" "skill/$s" feature.toml "~SKILL.md"
done
case_compare "skill/building-decks equals jun-skills/making-slides/skills/building-decks (+ feature.toml; SKILL.md, profile-format.md changed)" \
  jun-skills/making-slides/skills/building-decks skill/building-decks feature.toml "~SKILL.md" \
  "~reference/profile-format.md"
# Pull request 2: stale skills/building-decks paths in three files; the two tests find the
# sub-skills as siblings.
n="skill/making-slides equals jun-skills/making-slides without skills/ (+ feature.toml, README.md, tests/run.sh; 5 files changed)"
run compare jun-skills/making-slides skill/making-slides feature.toml README.md tests/run.sh \
  "~scripts/build_deck.py" "~scripts/make_sample_profile.py" "~slidekit/config.py" \
  "~tests/test_skill_meta.py" "~tests/test_portable.py"
# The four sub-skills are the only files of the old folder that are not in the new one.
missing="$(printf '%s\n' "$OUT" | grep -v '^only in jun-skills/making-slides: skills/' || true)"
if [ "$RC" -eq 1 ] && [ -z "$missing" ] && [ "$(printf '%s\n' "$OUT" | grep -c '^only in')" -eq 8 ]; then ok "$n"
else no "$n"; fi

finish
