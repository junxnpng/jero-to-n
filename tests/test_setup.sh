#!/usr/bin/env bash
# Tests for setup.sh and sync-from-vault.sh on a throwaway copy of this repo, a made-up relay
# folder and test config folders.
# Usage: tests/test_setup.sh
# Needs bash (3.2 or later), python3, rsync and git. Works on Linux and macOS.
# Everything happens in one new temp folder, removed at exit; the real home is never a target.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
TMP="$(mktemp -d)"  # on its own line: a failure stops the script here
if [ -z "$TMP" ] || [ ! -d "$TMP" ]; then echo "mktemp gave no folder" >&2; exit 1; fi
TMP="$(cd "$TMP" && env pwd -P)"
trap 'rm -rf -- "$TMP"' EXIT

W="$TMP/repo"            # copy of the work tree, made a git repo of its own below
H="$TMP/home"            # stands in for the real home
T="$TMP/target/.claude"  # a test config folder outside that home
mkdir -p "$W" "$H" "$TMP/target"
rsync -a --exclude .git --exclude '/dist*' --exclude .DS_Store "$REPO/" "$W/"
cd "$W"
export HOME="$H" PYTHONDONTWRITEBYTECODE=1
unset CLAUDE_CONFIG_DIR JERO_RELAY
GIT=(git -c user.name=test -c user.email=test@example.invalid -c commit.gpgsign=false)
"${GIT[@]}" init -q .
"${GIT[@]}" add -A
"${GIT[@]}" commit -q -m base

pass=0 fail=0 OUT="" RC=0
ok() { pass=$((pass + 1)); echo "ok   $1"; }
no() {
  fail=$((fail + 1)); echo "FAIL $1 (rc=$RC)"
  printf '%s\n' "$OUT" | sed 's/^/       /'
}
run() { set +e; OUT="$("$@" 2>&1)"; RC=$?; set -e; }
has() { case "$OUT" in *"$1"*) return 0 ;; *) return 1 ;; esac; }
sum() { python3 -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$1"; }

# --- setup.sh ----------------------------------------------------------------------------
n="dry run on a new machine: lists the links, exits 0, creates nothing"
run ./setup.sh --claude "$T"
if [ "$RC" -eq 0 ] && has "is not built yet" && has "missing: $T/settings.json" \
  && has "dry run, nothing changed" && [ ! -e dist ] && [ ! -e "$T" ]; then
  ok "$n"
else no "$n"; fi

n="--check exits 1 while something is pending"
run ./setup.sh --check --claude "$T"
if [ "$RC" -eq 1 ] && [ ! -e dist ] && [ ! -e "$T" ]; then ok "$n"; else no "$n"; fi

n="--apply stops before any change when a file is in the way"
mkdir -p "$T"
echo '{"theme": "dark"}' > "$T/settings.json"
run ./setup.sh --apply --claude "$T"
if [ "$RC" -eq 1 ] && has "refused, nothing changed" && has "not a link: $T/settings.json" \
  && [ ! -e dist ] && [ ! -e "$T/hooks" ] && [ -f "$T/settings.json" ] && [ ! -L "$T/settings.json" ]; then
  ok "$n"
else no "$n"; fi

n="the dry run names the option that is needed"
run ./setup.sh --claude "$T"
if [ "$RC" -eq 0 ] && has "./setup.sh --apply --backup-existing"; then ok "$n"; else no "$n"; fi

n="--apply --backup-existing moves the file to link-backups/ and links everything"
run ./setup.sh --apply --backup-existing --claude "$T"
moved="$(find "$T/link-backups" -name settings.json -type f 2>/dev/null | head -n 1 || true)"
if [ "$RC" -eq 0 ] && has "setup: done" && [ -L "$T/settings.json" ] && [ -L "$T/hooks" ] \
  && [ -L "$T/skills/making-slides" ] && [ -L "$T/agents/jflow-chief.md" ] \
  && [ -n "$moved" ] && [ "$(cat "$moved")" = '{"theme": "dark"}' ] \
  && python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$T/settings.json"; then
  ok "$n"
else no "$n"; fi

n="--check passes after --apply; a second --apply has nothing to do"
run ./setup.sh --check --claude "$T"
check_rc=$RC
run ./setup.sh --apply --claude "$T"
if [ "$check_rc" -eq 0 ] && [ "$RC" -eq 0 ] && has "nothing to do"; then ok "$n"; else no "$n"; fi

n="dry run after a source change shows the change and leaves dist/ alone"
before="$(sum dist/.claude/AGENTS.md)"
echo "- An extra rule." >> jun-harness/AGENTS.md
echo "new" > jun-harness/claude/extra.txt
run ./setup.sh --claude "$T"
if [ "$RC" -eq 0 ] && has "changed: .claude/AGENTS.md" && has "added: .claude/extra.txt" \
  && has "missing: $T/extra.txt" && [ "$(sum dist/.claude/AGENTS.md)" = "$before" ] \
  && [ ! -e dist/.claude/extra.txt ] && [ ! -e "$T/extra.txt" ]; then
  ok "$n"
else no "$n"; fi

n="--apply after a source change rebuilds and links the new entry"
run ./setup.sh --apply --claude "$T"
if [ "$RC" -eq 0 ] && grep -q "An extra rule" "$T/AGENTS.md" && [ -L "$T/extra.txt" ]; then
  ok "$n"
else no "$n"; fi

n="a removed source entry: its link is reported and removed as stale"
rm jun-harness/claude/extra.txt
run ./setup.sh --claude "$T"
dry_ok=0
if [ "$RC" -eq 0 ] && has "stale: $T/extra.txt" && [ -L "$T/extra.txt" ]; then dry_ok=1; fi
run ./setup.sh --apply --claude "$T"
if [ "$dry_ok" -eq 1 ] && [ "$RC" -eq 0 ] && [ ! -L "$T/extra.txt" ] && [ ! -e "$T/extra.txt" ]; then
  ok "$n"
else no "$n"; fi

n="a dist/ changed after its build stops --apply; nothing changes"
echo "# saved by a tool" >> dist/.claude/settings.json
before="$(sum dist/.claude/settings.json)"
run ./setup.sh --apply --claude "$T"
if [ "$RC" -eq 1 ] && has "was changed after its build" && has "changed: .claude/settings.json" \
  && [ "$(sum dist/.claude/settings.json)" = "$before" ]; then
  ok "$n"
else no "$n"; fi

n="--reset-dist keeps the changed dist/ aside and builds anew"
run ./setup.sh --apply --reset-dist --claude "$T"
kept="$(find . -maxdepth 1 -name 'dist.replaced-*' | head -n 1)"
if [ "$RC" -eq 0 ] && [ -n "$kept" ] && grep -q "saved by a tool" "$kept/.claude/settings.json" \
  && ! grep -q "saved by a tool" dist/.claude/settings.json \
  && python3 tools/distctl.py verify dist >/dev/null 2>&1; then
  ok "$n"
else no "$n"; fi

n="a link that points elsewhere counts as in the way and is moved with --backup-existing"
rm "$T/statusline.conf"
ln -s /nonexistent/statusline.conf "$T/statusline.conf"
run ./setup.sh --apply --claude "$T"
refused=0
if [ "$RC" -eq 1 ] && has "wrong: $T/statusline.conf"; then refused=1; fi
run ./setup.sh --apply --backup-existing --claude "$T"
if [ "$refused" -eq 1 ] && [ "$RC" -eq 0 ] \
  && [ "$(readlink "$T/statusline.conf")" = "$W/dist/.claude/statusline.conf" ]; then
  ok "$n"
else no "$n"; fi

n="a config folder that is a symlink is refused"
ln -s "$T" "$TMP/target/alias"
run ./setup.sh --apply --claude "$TMP/target/alias"
if [ "$RC" -eq 1 ] && has "is a symlink"; then ok "$n"; else no "$n"; fi

n="--backup-existing without --apply is a usage error"
run ./setup.sh --backup-existing --claude "$T"
if [ "$RC" -eq 2 ]; then ok "$n"; else no "$n"; fi

n="CLAUDE_CONFIG_DIR is the default config folder"
run env CLAUDE_CONFIG_DIR="$TMP/target/other" ./setup.sh
if [ "$RC" -eq 0 ] && has "config folder $TMP/target/other" && [ ! -e "$TMP/target/other" ]; then
  ok "$n"
else no "$n"; fi

n="a failing mktemp stops the run and removes nothing"
mkdir -p "$TMP/stub"
printf '#!/bin/sh\nexit 1\n' > "$TMP/stub/mktemp"
chmod +x "$TMP/stub/mktemp"
run env PATH="$TMP/stub:$PATH" ./setup.sh --claude "$T"
if [ "$RC" -ne 0 ] && ! has "nothing changed. To do it" && [ -f "$W/setup.sh" ] && [ -d "$W/dist" ]; then
  ok "$n"
else no "$n"; fi

n="a file where a folder is needed (DIR/skills) is in the way: refused whole, or moved"
T3="$TMP/target3/.claude"
mkdir -p "$T3"
echo "not a folder" > "$T3/skills"
run ./setup.sh --apply --claude "$T3"
refused=0
if [ "$RC" -eq 1 ] && has "not a folder: $T3/skills" && [ ! -e "$T3/settings.json" ] \
  && [ ! -L "$T3/settings.json" ] && [ -f "$T3/skills" ]; then refused=1; fi
run ./setup.sh --apply --backup-existing --claude "$T3"
if [ "$refused" -eq 1 ] && [ "$RC" -eq 0 ] && [ -L "$T3/skills/making-slides" ] \
  && [ -L "$T3/settings.json" ] && [ -n "$(find "$T3/link-backups" -name skills -type f)" ]; then
  ok "$n"
else no "$n"; fi

if [ -d "$TMP/REPO" ]; then  # case-insensitive file system (macOS default)
  n="the repo under another spelling of its name still sees its own links"
  run "$TMP/REPO/setup.sh" --check --claude "$T"
  if [ "$RC" -eq 0 ] && has "links are in place"; then ok "$n"; else no "$n"; fi
else
  echo "skip the other-spelling test (case-sensitive file system)"
fi

n="an entry name that holds ' -> ' does not move a different entry"
T4="$TMP/target4/.claude"
mkdir -p "$T4"
echo odd > "jun-harness/claude/notes -> old.txt"
echo "keep me" > "$T4/notes"
ln -s /nonexistent "$T4/notes -> old.txt"
run ./setup.sh --apply --backup-existing --claude "$T4"
if [ "$RC" -eq 0 ] && [ -f "$T4/notes" ] && [ ! -L "$T4/notes" ] && [ "$(cat "$T4/notes")" = "keep me" ] \
  && [ "$(readlink "$T4/notes -> old.txt")" = "$W/dist/.claude/notes -> old.txt" ]; then
  ok "$n"
else no "$n"; fi
rm "jun-harness/claude/notes -> old.txt"

# --- sync-from-vault.sh ------------------------------------------------------------------
rm -f .relay-kept.sha256  # the real repo's kept files are its own business: start with none
"${GIT[@]}" add -A
"${GIT[@]}" commit -q -m "state after the setup tests"
R="$TMP/relay"  # a made-up relay: this repo's sources in the relay layout, then changed
mkdir -p "$R/jun-scripts"
rsync -a --exclude .DS_Store jun-harness jun-skills "$R/"
rsync -a tools link.sh skills.list "$R/jun-scripts/"
find "$R" -type f -exec chmod 644 {} +  # the relay drops executable bits

n="sync: a relay equal to the repo needs nothing"
./sync-from-vault.sh --scripts-seen --relay "$R" >/dev/null
"${GIT[@]}" add -A
"${GIT[@]}" commit -q -m "relay scripts reviewed"
run ./sync-from-vault.sh --relay "$R"
if [ "$RC" -eq 0 ] && has "already matches the relay"; then ok "$n"; else no "$n"; fi

echo "- A rule from work." >> "$R/jun-harness/AGENTS.md"
printf '#!/usr/bin/env bash\necho new\n' > "$R/jun-harness/claude/new-tool.sh"
rm "$R/jun-harness/claude/agents/jflow-web.md"
echo "# a new comment" >> "$R/jun-scripts/skills.list"
echo "# relay-only change" >> "$R/jun-scripts/link.sh"
echo >> "$R/jun-harness/claude/jflow/config.json"  # still JSON; only this repo's copy is linked

n="sync dry run lists added, changed and deleted files and changes nothing"
run ./sync-from-vault.sh --relay "$R"
if [ "$RC" -eq 0 ] && has "jun-harness/AGENTS.md" && has "jun-harness/claude/new-tool.sh" \
  && has "deleting jun-harness/claude/agents/jflow-web.md" && has "skills.list" \
  && has "build scripts (link.sh, tools/) changed" && has "dry run, nothing changed" \
  && has "mirrored jflow config changes" \
  && [ -z "$("${GIT[@]}" status --porcelain)" ]; then
  ok "$n"
else no "$n"; fi

n="sync --apply mirrors the relay, restores executable bits, leaves the scripts alone"
run ./sync-from-vault.sh --apply --relay "$R"
if [ "$RC" -eq 0 ] && grep -q "A rule from work" jun-harness/AGENTS.md \
  && [ -x jun-harness/claude/new-tool.sh ] && [ ! -e jun-harness/claude/agents/jflow-web.md ] \
  && grep -q "a new comment" skills.list && ! grep -q "relay-only change" link.sh \
  && [ -x jun-harness/claude/hooks/secret_guard.py ] \
  && [ -z "$("${GIT[@]}" status --porcelain -- link.sh tools setup.sh)" ]; then
  ok "$n"
else no "$n"; fi

n="sync leaves files alone that git ignores in the mirrored folders"
"${GIT[@]}" add -A
"${GIT[@]}" commit -q -m synced-1
mkdir -p jun-skills/making-slides/.venv
echo local > jun-skills/making-slides/.venv/marker
echo "- One more rule." >> "$R/jun-harness/AGENTS.md"
run ./sync-from-vault.sh --apply --relay "$R"
if [ "$RC" -eq 0 ] && grep -q "One more rule" jun-harness/AGENTS.md \
  && ! has "mirrored jflow config" \
  && [ "$(cat jun-skills/making-slides/.venv/marker)" = local ]; then
  ok "$n"
else no "$n"; fi

n="sync stops when rsync fails"
printf '#!/bin/sh\necho "rsync: made-up failure" >&2\nexit 23\n' > "$TMP/stub/rsync"
chmod +x "$TMP/stub/rsync"
mkdir -p "$TMP/stub2"
mv "$TMP/stub/rsync" "$TMP/stub2/rsync"
run env PATH="$TMP/stub2:$PATH" ./sync-from-vault.sh --relay "$R"
if [ "$RC" -eq 1 ] && has "rsync failed" && ! has "already matches"; then ok "$n"; else no "$n"; fi

n="sync --apply refuses while the mirrored paths have uncommitted changes"
echo "- Another rule." >> "$R/jun-harness/AGENTS.md"
run ./sync-from-vault.sh --apply --relay "$R"
if [ "$RC" -eq 1 ] && has "uncommitted changes" && ! grep -q "Another rule" jun-harness/AGENTS.md; then
  ok "$n"
else no "$n"; fi
"${GIT[@]}" add -A
"${GIT[@]}" commit -q -m synced

# --- local folders: folders under jun-harness/ that are this repo's own ---
n="a folder named in harness-local.list survives --apply uncommitted, and the relay's is not mirrored"
echo "mytool" >> harness-local.list
mkdir jun-harness/mytool "$R/jun-harness/mytool"
echo "a plan" > jun-harness/mytool/plan.md
echo "from the relay" > "$R/jun-harness/mytool/other.md"
run ./sync-from-vault.sh --apply --relay "$R"
if [ "$RC" -eq 0 ] && grep -q "Another rule" jun-harness/AGENTS.md \
  && [ "$(cat jun-harness/mytool/plan.md)" = "a plan" ] && [ ! -e jun-harness/mytool/other.md ] \
  && has "the relay holds jun-harness/mytool" && ! has "mytool/plan.md" && ! has "mytool/other.md"; then
  ok "$n"
else no "$n"; fi

n="without its line in harness-local.list the same folder stops --apply (uncommitted)"
"${GIT[@]}" add -A -- jun-harness/AGENTS.md
"${GIT[@]}" commit -q -m "synced again"
echo "- A third rule." >> "$R/jun-harness/AGENTS.md"
"${GIT[@]}" checkout -q -- harness-local.list
run ./sync-from-vault.sh --apply --relay "$R"
if [ "$RC" -eq 1 ] && has "uncommitted changes" && has "jun-harness/mytool" \
  && [ -f jun-harness/mytool/plan.md ] && ! grep -q "third rule" jun-harness/AGENTS.md; then
  ok "$n"
else no "$n"; fi

n="sync refuses a harness-local.list it cannot read and changes nothing"
echo "../elsewhere" >> harness-local.list
run ./sync-from-vault.sh --apply --relay "$R"
if [ "$RC" -eq 1 ] && has "cannot read harness-local.list" && ! grep -q "third rule" jun-harness/AGENTS.md; then
  ok "$n"
else no "$n"; fi
"${GIT[@]}" checkout -q -- harness-local.list
rm -r jun-harness/mytool "$R/jun-harness/mytool"  # the relay's third rule stays pending for the tests below

n="sync --scripts-diff shows the relay's script change; --scripts-seen silences the note"
run ./sync-from-vault.sh --scripts-diff --relay "$R"
diff_ok=0
if [ "$RC" -eq 0 ] && has "+# relay-only change"; then diff_ok=1; fi
./sync-from-vault.sh --scripts-seen --relay "$R" >/dev/null
run ./sync-from-vault.sh --relay "$R"
if [ "$diff_ok" -eq 1 ] && [ "$RC" -eq 0 ] && ! has "build scripts (link.sh, tools/) changed"; then
  ok "$n"
else no "$n"; fi

n="sync refuses a relay file that holds a secret and prints only its kind"
fake="sk-ant-$(printf 'a%.0s' 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24)"
echo "key = $fake" > "$R/jun-skills/making-slides/notes.txt"
run ./sync-from-vault.sh --apply --relay "$R"
if [ "$RC" -eq 1 ] && has "secret in" && has "Anthropic API key" && ! has "$fake" \
  && [ ! -e jun-skills/making-slides/notes.txt ]; then
  ok "$n"
else no "$n"; fi
rm "$R/jun-skills/making-slides/notes.txt"

# --- kept files: mirrored files this repo keeps its own version of ---
K=jun-skills/making-slides/scripts/render_figure.py
n="sync --keep refuses a path outside the mirrored folders, a .. path and a file the relay lacks"
run ./sync-from-vault.sh --keep link.sh --relay "$R"; rc_a=$RC
run ./sync-from-vault.sh --keep jun-skills/../link.sh --relay "$R"; rc_b=$RC
run ./sync-from-vault.sh --keep jun-skills/making-slides/none.py --relay "$R"
if [ "$rc_a" -eq 1 ] && [ "$rc_b" -eq 1 ] && [ "$RC" -eq 1 ] && has "not a plain file in" \
  && [ ! -e .relay-kept.sha256 ]; then
  ok "$n"
else no "$n"; fi

n="a kept file is left out of the plan and survives --apply; the rest is mirrored"
./sync-from-vault.sh --keep "$K" --relay "$R" >/dev/null
echo "# this node's change" >> "$K"
"${GIT[@]}" add -A
"${GIT[@]}" commit -q -m "keep our render_figure.py"
run ./sync-from-vault.sh --relay "$R"
dry_ok=0
if [ "$RC" -eq 0 ] && has "jun-harness/AGENTS.md" && ! has " $K" && ! has "the relay changed" \
  && has "1 kept file(s) are not mirrored"; then dry_ok=1; fi
run ./sync-from-vault.sh --apply --relay "$R"
if [ "$dry_ok" -eq 1 ] && [ "$RC" -eq 0 ] && grep -q "this node's change" "$K" \
  && grep -q "Another rule" jun-harness/AGENTS.md; then
  ok "$n"
else no "$n"; fi
"${GIT[@]}" add -A
"${GIT[@]}" commit -q -m synced-kept

n="sync says when the relay changes a kept file, until --keep records the new version"
echo "# a change at the source" >> "$R/$K"
run ./sync-from-vault.sh --relay "$R"
said=0
if [ "$RC" -eq 0 ] && has "the relay changed $K" && has "--keep $K" \
  && has "already matches the relay"; then said=1; fi
./sync-from-vault.sh --keep "$K" --relay "$R" >/dev/null
run ./sync-from-vault.sh --relay "$R"
if [ "$said" -eq 1 ] && [ "$RC" -eq 0 ] && ! has "the relay changed" \
  && grep -q "this node's change" "$K" && ! grep -q "a change at the source" "$K"; then
  ok "$n"
else no "$n"; fi

n="sync says when a kept file equals the relay's again"
cp "$R/$K" "$K"
run ./sync-from-vault.sh --relay "$R"
if [ "$RC" -eq 0 ] && has "kept file $K equals the relay's again"; then ok "$n"; else no "$n"; fi
"${GIT[@]}" checkout -q -- "$K"

n="a kept file stays when the relay drops it"
"${GIT[@]}" add -A
"${GIT[@]}" commit -q -m "kept list refreshed"
rm "$R/$K"
echo "- A rule after the drop." >> "$R/jun-harness/AGENTS.md"
run ./sync-from-vault.sh --apply --relay "$R"
if [ "$RC" -eq 0 ] && has "the relay no longer has $K" && grep -q "this node's change" "$K" \
  && grep -q "A rule after the drop" jun-harness/AGENTS.md; then
  ok "$n"
else no "$n"; fi
"${GIT[@]}" add -A
"${GIT[@]}" commit -q -m synced-after-drop
cp "$K" "$R/$K"

n="sync refuses a kept list it cannot read and changes nothing"
echo "not-a-hash  $K" >> .relay-kept.sha256
echo "- A rule that must wait." >> "$R/jun-harness/AGENTS.md"
run ./sync-from-vault.sh --apply --relay "$R"
if [ "$RC" -eq 1 ] && has "expected '<sha256>  <path>'" \
  && ! grep -q "A rule that must wait" jun-harness/AGENTS.md; then
  ok "$n"
else no "$n"; fi
"${GIT[@]}" checkout -q -- .relay-kept.sha256

n="sync refuses a relay that is not whole (a missing folder deletes nothing here)"
mv "$R/jun-skills" "$R/jun-skills.away"
run ./sync-from-vault.sh --apply --relay "$R"
if [ "$RC" -eq 1 ] && has "missing or not a real folder" && [ -f jun-skills/making-slides/SKILL.md ]; then
  ok "$n"
else no "$n"; fi
mv "$R/jun-skills.away" "$R/jun-skills"

n="sync without a relay folder is a usage error"
run ./sync-from-vault.sh
if [ "$RC" -eq 2 ] && has "no relay folder"; then ok "$n"; else no "$n"; fi

echo "tests: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
