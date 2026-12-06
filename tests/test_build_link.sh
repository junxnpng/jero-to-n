#!/usr/bin/env bash
# Tests for tools/merge.py and link.sh on a throwaway copy of this repo and test homes.
# Usage: tests/test_build_link.sh
# Needs bash (3.2 or later), python3 and rsync. Works on Linux and macOS.
# Everything happens in one new temp folder, removed at exit; the real home is never a target.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
TMP="$(mktemp -d)"  # on its own line: a failure stops the script here
if [ -z "$TMP" ] || [ ! -d "$TMP" ]; then echo "mktemp gave no folder" >&2; exit 1; fi
TMP="$(cd "$TMP" && env pwd -P)"
trap 'rm -rf -- "$TMP"' EXIT

W="$TMP/repo"            # copy of the work tree (no .git: sources are found by walking)
H="$TMP/home"            # stands in for the real home (HOME points here in every run)
T="$TMP/target/.claude"  # a test config folder outside that home
mkdir -p "$W" "$H" "$TMP/target"
rsync -a --exclude .git --exclude /dist --exclude .DS_Store "$REPO/" "$W/"
cd "$W"
export HOME="$H" PYTHONDONTWRITEBYTECODE=1

pass=0 fail=0 OUT="" RC=0
ok() { pass=$((pass + 1)); echo "ok   $1"; }
no() {
  fail=$((fail + 1)); echo "FAIL $1"
  printf '%s\n' "$OUT" | sed 's/^/       /'
}
run() { set +e; OUT="$("$@" 2>&1)"; RC=$?; set -e; }
has() { case "$OUT" in *"$1"*) return 0 ;; *) return 1 ;; esac; }

# --- build -------------------------------------------------------------------------------
n="merge builds dist/ and it matches its MANIFEST"
run python3 tools/merge.py --out dist
if [ "$RC" -eq 0 ] && python3 tools/distctl.py verify dist >/dev/null 2>&1; then ok "$n"; else no "$n"; fi

n="merge works without a TOML module when there is no codex/config.toml"
run python3 -c '
import runpy, sys
sys.modules["tomllib"] = None
sys.modules["tomli"] = None
sys.path.insert(0, "tools")
sys.argv = ["merge.py", "--out", "dist"]
runpy.run_path("tools/merge.py", run_name="__main__")
'
if [ "$RC" -eq 0 ] && has "merge:"; then ok "$n"; else no "$n"; fi

n="a folder under jun-harness/ stops the build unless harness-local.list names it; then it is not built"
cp harness-local.list "$TMP/harness-local.list.orig"
mkdir jun-harness/mytool
echo "a plan" > jun-harness/mytool/plan.md
run python3 tools/merge.py --out dist
refused=0
if [ "$RC" -eq 1 ] && has "jun-harness/mytool/plan.md: unknown item"; then refused=1; fi
echo "mytool" >> harness-local.list
run python3 tools/merge.py --out dist
if [ "$refused" -eq 1 ] && [ "$RC" -eq 0 ] && ! grep -q mytool dist/MANIFEST \
  && python3 tools/distctl.py verify dist >/dev/null 2>&1; then
  ok "$n"
else no "$n"; fi

n="a harness-local.list that names a built folder or a path stops the build"
echo "claude" >> harness-local.list
run python3 tools/merge.py --out dist
built=0
if [ "$RC" -eq 1 ] && has "claude is a folder the build reads"; then built=1; fi
cp "$TMP/harness-local.list.orig" harness-local.list
echo "../elsewhere" >> harness-local.list
run python3 tools/merge.py --out dist
if [ "$built" -eq 1 ] && [ "$RC" -eq 1 ] && has "is not a folder name"; then ok "$n"; else no "$n"; fi
cp "$TMP/harness-local.list.orig" harness-local.list
rm -r jun-harness/mytool
run python3 tools/merge.py --out dist  # back to the build the tests below start from

# --- link --------------------------------------------------------------------------------
n="link --check lists missing links, exits 1 and creates nothing"
run bash link.sh --check --claude "$T"
if [ "$RC" -eq 1 ] && has "missing: $T/settings.json" && [ ! -e "$T" ]; then ok "$n"; else no "$n"; fi

n="link makes one link per entry; skills/ and agents/ are real folders"
run bash link.sh --claude "$T"
if [ "$RC" -eq 0 ] && has "link: ok" \
  && [ -L "$T/settings.json" ] && [ -L "$T/CLAUDE.md" ] && [ -L "$T/hooks" ] \
  && [ -d "$T/skills" ] && [ ! -L "$T/skills" ] && [ -L "$T/skills/making-slides" ] \
  && [ -f "$T/skills/building-decks/SKILL.md" ] \
  && [ -d "$T/agents" ] && [ ! -L "$T/agents" ] && [ -L "$T/agents/ws-chief.md" ]; then
  ok "$n"
else no "$n"; fi

n="link --check passes after linking"
run bash link.sh --check --claude "$T"
if [ "$RC" -eq 0 ] && has "link --check: ok"; then ok "$n"; else no "$n"; fi

n="linking again changes nothing"
run bash link.sh --claude "$T"
if [ "$RC" -eq 0 ] && has "0 new"; then ok "$n"; else no "$n"; fi

n="an existing file is never overwritten: all problems listed, nothing linked"
T2="$TMP/target2/.claude"
mkdir -p "$T2"
echo '{"theme": "dark"}' > "$T2/settings.json"
run bash link.sh --claude "$T2"
if [ "$RC" -eq 1 ] && has "not a link: $T2/settings.json" && [ ! -e "$T2/hooks" ] \
  && [ "$(cat "$T2/settings.json")" = '{"theme": "dark"}' ]; then
  ok "$n"
else no "$n"; fi

n="the real home is refused without --allow-real-home"
run bash link.sh --claude "$H/.claude"
if [ "$RC" -eq 1 ] && has "is in the real home" && [ ! -e "$H/.claude" ]; then ok "$n"; else no "$n"; fi

n="--check may inspect the real home (it changes nothing)"
run bash link.sh --check --claude "$H/.claude"
if [ "$RC" -eq 1 ] && has "missing: $H/.claude/settings.json" && [ ! -e "$H/.claude" ]; then
  ok "$n"
else no "$n"; fi

mkdir -p "$TMP/casetest/.claude"
if [ -d "$TMP/casetest/.CLAUDE" ]; then  # case-insensitive file system (macOS default)
  n="the real home is refused under another spelling of its name (case-insensitive fs)"
  H2="$TMP/home2"  # its own home, so a failure here leaves the other tests alone
  mkdir -p "$H2/.claude"
  run env HOME="$H2" bash link.sh --claude "$H2/.CLAUDE"
  if [ "$RC" -eq 1 ] && has "is in the real home" && [ ! -e "$H2/.claude/settings.json" ]; then
    ok "$n"
  else no "$n"; fi
else
  echo "skip the case-insensitive spelling test (case-sensitive file system)"
fi

n="--allow-real-home links the real home"
run bash link.sh --allow-real-home --claude "$H/.claude"
if [ "$RC" -eq 0 ] && [ -L "$H/.claude/settings.json" ]; then ok "$n"; else no "$n"; fi

n="--entries-from plans against a build made elsewhere and works with --check only"
python3 tools/merge.py --out "$TMP/elsewhere" >/dev/null
echo extra > "$TMP/elsewhere/.claude/extra.txt"
run bash link.sh --check --entries-from "$TMP/elsewhere" --claude "$T"
plan_ok=0
if [ "$RC" -eq 1 ] && [ "$OUT" = "missing: $T/extra.txt" ]; then plan_ok=1; fi
run bash link.sh --entries-from "$TMP/elsewhere" --claude "$T"
if [ "$plan_ok" -eq 1 ] && [ "$RC" -eq 2 ] && [ ! -e "$T/extra.txt" ]; then ok "$n"; else no "$n"; fi

# --- rebuild -----------------------------------------------------------------------------
n="a link whose dist entry is gone is removed as stale; other links stay"
rm jun-harness/claude/agents/ws-web.md
ln -s /nonexistent "$T/agents/hand-made-alias"
run python3 tools/merge.py --out dist
merge_rc=$RC
run bash link.sh --claude "$T"
if [ "$merge_rc" -eq 0 ] && [ "$RC" -eq 0 ] && has "removed stale: $T/agents/ws-web.md" \
  && [ ! -L "$T/agents/ws-web.md" ] && [ -L "$T/agents/ws-chief.md" ] \
  && [ -L "$T/agents/hand-made-alias" ]; then
  ok "$n"
else no "$n"; fi

n="Finder metadata (.DS_Store) in the sources or in dist/ does not stop a rebuild"
touch jun-harness/.DS_Store jun-harness/claude/.DS_Store jun-skills/making-slides/.DS_Store
touch dist/.DS_Store dist/.claude/.DS_Store
run python3 tools/merge.py --out dist
if [ "$RC" -eq 0 ] && ! grep -q "DS_Store" dist/MANIFEST; then ok "$n"; else no "$n"; fi

n=".DS_Store in dist/ is never linked and does not fail --check"
touch dist/.claude/.DS_Store dist/.claude/agents/.DS_Store
run bash link.sh --claude "$T"
link_rc=$RC
run bash link.sh --check --claude "$T"
if [ "$link_rc" -eq 0 ] && [ "$RC" -eq 0 ] && [ ! -e "$T/.DS_Store" ] && [ ! -e "$T/agents/.DS_Store" ]; then
  ok "$n"
else no "$n"; fi

n="a hand edit in dist/ stops the next build"
echo "# edited" >> dist/.claude/AGENTS.md
run python3 tools/merge.py --out dist
if [ "$RC" -eq 1 ] && has "changed: .claude/AGENTS.md"; then ok "$n"; else no "$n"; fi

echo "tests: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
