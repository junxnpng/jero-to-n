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
  && [ -d "$T/agents" ] && [ ! -L "$T/agents" ] && [ -L "$T/agents/jflow-chief.md" ]; then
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

# --- jflow -------------------------------------------------------------------------------
JC="$TMP/target/.config/jflow/config.json"  # outside the test home, like $T
MAC_CONF="$W/dist/.claude/jflow/config.mac.json"

n="this repo's jflow config is the mirrored one without its GPT keys: same other keys and roles"
run python3 -c '
import json, sys
theirs, ours = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3])
gpt = {k for k in theirs if k.startswith("gpt_") or k == "codex_bin"}  # no GPT review on this node
gaps = sorted((set(theirs) - gpt) ^ set(ours)) + sorted(set(theirs["roles"]) ^ set(ours["roles"]))
gaps += sorted((set(theirs["slots"]) - {"gpt"}) ^ set(ours["slots"]))
print("gpt keys left out:", sorted(gpt), "differs in:", gaps)
sys.exit(1 if gaps or "gpt_root" not in gpt else 0)
' jun-harness/claude/jflow/config.json mac-harness/claude/jflow/config.mac.json
if [ "$RC" -eq 0 ]; then ok "$n"; else no "$n"; fi

n="this repo's jflow config passes the delivery script's own config check"
run python3 -c '
import os, sys
sys.path[:0] = ["jun-harness/claude/jflow/bin", "jun-harness/claude/jflow/lib"]
import deliver, jflowledger
cfg = jflowledger.load_config({"JFLOW_CONFIG": os.path.abspath(sys.argv[1]), "HOME": os.environ["HOME"]})
problem = deliver.check_config(cfg)
print("check_config:", problem, "enabled:", cfg.enabled)
sys.exit(0 if problem is None and cfg.enabled else 1)
' mac-harness/claude/jflow/config.mac.json
if [ "$RC" -eq 0 ]; then ok "$n"; else no "$n"; fi

n="linking --claude alone leaves jflow off: no config link is planned or made"
run bash link.sh --check --claude "$T"
if [ "$RC" -eq 0 ] && ! has "config.json" && [ ! -e "$TMP/target/.config" ]; then ok "$n"; else no "$n"; fi

n="--check --jflow-config lists the missing link and creates nothing"
run bash link.sh --check --jflow-config "$JC"
if [ "$RC" -eq 1 ] && [ "$OUT" = "missing: $JC" ] && [ ! -e "$TMP/target/.config" ]; then
  ok "$n"
else no "$n"; fi

n="--jflow-config links this repo's own config; --check passes; linking again changes nothing"
run bash link.sh --jflow-config "$JC"
link_rc=$RC
run bash link.sh --check --jflow-config "$JC"
check_rc=$RC
run bash link.sh --jflow-config "$JC"
if [ "$link_rc" -eq 0 ] && [ "$check_rc" -eq 0 ] && [ "$RC" -eq 0 ] && has "0 new" \
  && [ "$(readlink "$JC")" = "$MAC_CONF" ] \
  && python3 -c 'import json, sys; json.load(open(sys.argv[1]))' "$JC"; then
  ok "$n"
else no "$n"; fi

n="a config file in the way is never overwritten"
JC2="$TMP/target2/.config/jflow/config.json"
mkdir -p "$(dirname "$JC2")"
echo '{"enabled": false}' > "$JC2"
run bash link.sh --jflow-config "$JC2"
if [ "$RC" -eq 1 ] && has "not a link: $JC2" && [ "$(cat "$JC2")" = '{"enabled": false}' ]; then
  ok "$n"
else no "$n"; fi

n="--jflow-config is refused in the real home without --allow-real-home"
H3="$TMP/home3"  # its own home: nothing may appear in it
mkdir -p "$H3"
run env HOME="$H3" bash link.sh --jflow-config "$H3/.config/jflow/config.json"
if [ "$RC" -eq 1 ] && has "is in the real home" && [ -z "$(ls -A "$H3")" ]; then ok "$n"; else no "$n"; fi

n="a build without the jflow config refuses --jflow-config"
python3 tools/merge.py --out "$TMP/noconf" >/dev/null
rm "$TMP/noconf/.claude/jflow/config.mac.json"
run bash link.sh --check --entries-from "$TMP/noconf" --jflow-config "$TMP/target3/config.json"
if [ "$RC" -eq 1 ] && has "has no jflow config"; then ok "$n"; else no "$n"; fi

n="--allow-real-home links the jflow config in the real home; --check passes"
run env HOME="$H3" bash link.sh --allow-real-home --jflow-config "$H3/.config/jflow/config.json"
link_rc=$RC
run env HOME="$H3" bash link.sh --check --jflow-config "$H3/.config/jflow/config.json"
if [ "$link_rc" -eq 0 ] && [ "$RC" -eq 0 ] \
  && [ "$(readlink "$H3/.config/jflow/config.json")" = "$MAC_CONF" ]; then
  ok "$n"
else no "$n"; fi

n="a real home whose .config is a symlink is still refused"
H4="$TMP/home4"
mkdir -p "$H4/dotfiles"
ln -s "$H4/dotfiles" "$H4/.config"
run env HOME="$H4" bash link.sh --jflow-config "$H4/.config/jflow/config.json"
if [ "$RC" -eq 1 ] && has "is in the real home" && [ -z "$(ls -A "$H4/dotfiles")" ]; then
  ok "$n"
else no "$n"; fi

n="a path with .. below a folder that does not exist is refused"
H5="$TMP/home5"
mkdir -p "$H5"
run env HOME="$H5" bash link.sh --jflow-config "$H5/x/../.config/jflow/config.json"
if [ "$RC" -eq 1 ] && has "has .. below a folder that does not exist" && [ -z "$(ls -A "$H5")" ]; then
  ok "$n"
else no "$n"; fi

n="another spelling of .config is refused in the real home before the folder exists"
H6="$TMP/home6"
mkdir -p "$H6"
run env HOME="$H6" bash link.sh --jflow-config "$H6/.Config/jflow/config.json"
if [ "$RC" -eq 1 ] && has "is in the real home" && [ -z "$(ls -A "$H6")" ]; then ok "$n"; else no "$n"; fi

n="a file where the config's folder is needed: listed as a problem, nothing linked"
T4="$TMP/target4"
mkdir -p "$T4/.config"
echo in-the-way > "$T4/.config/jflow"
run bash link.sh --check --claude "$T4/.claude" --jflow-config "$T4/.config/jflow/config.json"
check_ok=0
if [ "$RC" -eq 1 ] && has "not a folder: $T4/.config/jflow"; then check_ok=1; fi
run bash link.sh --claude "$T4/.claude" --jflow-config "$T4/.config/jflow/config.json"
if [ "$check_ok" -eq 1 ] && [ "$RC" -eq 1 ] && has "not a folder: $T4/.config/jflow" \
  && has "nothing changed" && [ ! -e "$T4/.claude" ] \
  && [ "$(cat "$T4/.config/jflow")" = in-the-way ]; then
  ok "$n"
else no "$n"; fi

n="a link at the config path that points elsewhere is reported as wrong and left alone"
JC5="$TMP/target5/.config/jflow/config.json"
mkdir -p "$(dirname "$JC5")"
ln -s /nonexistent/config.json "$JC5"
run bash link.sh --jflow-config "$JC5"
if [ "$RC" -eq 1 ] && has "wrong: $JC5 -> /nonexistent/config.json" \
  && [ "$(readlink "$JC5")" = /nonexistent/config.json ]; then
  ok "$n"
else no "$n"; fi

n="a config path with a blank and an apostrophe is linked as given"
JC6="$TMP/target/it's here/.config/jflow/config.json"
run bash link.sh --jflow-config "$JC6"
if [ "$RC" -eq 0 ] && [ "$(readlink "$JC6")" = "$MAC_CONF" ]; then ok "$n"; else no "$n"; fi

n="one path named by two options is refused before anything is linked"
T7="$TMP/target7/.claude"
run bash link.sh --claude "$T7" --jflow-config "$T7/settings.json"
if [ "$RC" -eq 1 ] && has "is named by two options" && [ ! -e "$TMP/target7" ]; then ok "$n"; else no "$n"; fi

n="the <home> shorthand plans no jflow config; a correct --agents-skills link passes --check"
python3 tools/merge.py --out "$TMP/full" >/dev/null
mkdir -p "$TMP/full/.codex" "$TMP/full/.agents/skills"  # a build that has every part
T8="$TMP/target8"
run bash link.sh --check --entries-from "$TMP/full" "$T8"
short_ok=0
if [ "$RC" -eq 1 ] && has "missing: $T8/.agents/skills" && has "missing: $T8/.claude/settings.json" \
  && ! has ".config"; then short_ok=1; fi
mkdir -p "$T8/.agents"
ln -s "$W/dist/.agents/skills" "$T8/.agents/skills"
run bash link.sh --check --entries-from "$TMP/full" --agents-skills "$T8/.agents/skills"
if [ "$short_ok" -eq 1 ] && [ "$RC" -eq 0 ] && has "link --check: ok (1 link(s))"; then ok "$n"; else no "$n"; fi

# --- rebuild -----------------------------------------------------------------------------
n="a link whose dist entry is gone is removed as stale; other links stay"
rm jun-harness/claude/agents/jflow-web.md
ln -s /nonexistent "$T/agents/hand-made-alias"
run python3 tools/merge.py --out dist
merge_rc=$RC
run bash link.sh --claude "$T"
if [ "$merge_rc" -eq 0 ] && [ "$RC" -eq 0 ] && has "removed stale: $T/agents/jflow-web.md" \
  && [ ! -L "$T/agents/jflow-web.md" ] && [ -L "$T/agents/jflow-chief.md" ] \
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
