#!/usr/bin/env bash
# Tests of ../install.sh on temporary folders only. Never touches a real home.
# A copy of install.sh runs beside two made-up skills (alpha, beta), so the tests do not
# depend on which skills exist; one last test lists the real skills/ into a temporary folder.
# usage: test_install.sh
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd -P)"
REAL_SRC="$(dirname "$HERE")"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/jreview-install-test.XXXXXX")" || exit 1
WORK="$(cd "$WORK" && pwd -P)"
trap 'rm -rf -- "$WORK"' EXIT
# Second guard: even a call that loses its --skills-dir cannot reach the real ~/.claude.
mkdir "$WORK/fakehome"
export HOME="$WORK/fakehome"

FAILS=0
PASSES=0
ok() { echo "ok: $1"; PASSES=$((PASSES + 1)); }
fail() { echo "FAIL: $1" >&2; FAILS=$((FAILS + 1)); }
expect() { # $1 = name, $2 = expected exit code, rest = command
  local name="$1" want="$2" got=0
  shift 2
  "$@" > "$WORK/out.txt" 2>&1 || got=$?
  if [ "$got" = "$want" ]; then ok "$name"; else
    fail "$name (exit $got, wanted $want)"
    sed 's/^/    /' "$WORK/out.txt" >&2
  fi
}
out_has() { # $1 = name, $2 = fixed text the last output must contain
  if grep -qF -- "$2" "$WORK/out.txt"; then ok "$1"; else
    fail "$1 (no '$2' in output)"
    sed 's/^/    /' "$WORK/out.txt" >&2
  fi
}
link_is() { # $1 = name, $2 = link path, $3 = wanted target
  if [ -L "$2" ] && [ "$(readlink "$2")" = "$3" ]; then ok "$1"; else fail "$1"; fi
}

SRC="$WORK/jreview"
mkdir -p "$SRC/skills/alpha" "$SRC/skills/beta" "$SRC/skills/no-skill-md"
cp "$REAL_SRC/install.sh" "$SRC/install.sh"
for s in alpha beta; do printf -- '---\nname: %s\n---\n' "$s" > "$SRC/skills/$s/SKILL.md"; done
I="$SRC/install.sh"
S="$WORK/skills"
mkdir "$S"

# --- usage
expect "no skill name is a usage error" 2 "$I" --skills-dir "$S"
expect "--apply without a name is a usage error" 2 "$I" --apply --skills-dir "$S"
expect "unknown option is a usage error" 2 "$I" --bogus alpha --skills-dir "$S"
expect "two modes are a usage error" 2 "$I" --apply --remove alpha --skills-dir "$S"
expect "--list with a name is a usage error" 2 "$I" --list alpha --skills-dir "$S"
expect "--skills-dir without a value is a usage error" 2 "$I" alpha --skills-dir

expect "--help prints usage and exits 0" 0 "$I" --help
expect "HOME unset with --skills-dir works" 0 env -u HOME "$I" alpha --skills-dir "$S"
expect "HOME unset without --skills-dir is refused" 1 env -u HOME "$I" alpha

# --- refusals before anything changes
expect "unknown skill is refused" 1 "$I" --apply gamma --skills-dir "$S"
expect "folder without SKILL.md is not a skill" 1 "$I" --apply no-skill-md --skills-dir "$S"
expect "bad skill name is refused" 1 "$I" --apply ../alpha --skills-dir "$S"
expect "skill named twice is refused" 1 "$I" --apply alpha alpha --skills-dir "$S"
expect "relative skills folder is refused" 1 "$I" --apply alpha --skills-dir relative/path
expect "missing skills folder is refused" 1 "$I" --apply alpha --skills-dir "$WORK/none"
ln -s "$S" "$WORK/skills-link"
expect "skills folder that is a symlink is refused" 1 "$I" --apply alpha --skills-dir "$WORK/skills-link"
expect "skills/ itself as skills folder is refused" 1 "$I" --apply alpha --skills-dir "$SRC/skills"
if [ -z "$(ls -A "$S")" ]; then ok "refusals changed nothing"; else fail "refusals changed $S"; fi

# --- list, dry run, apply, check
expect "--list works before any install" 0 "$I" --list --skills-dir "$S"
out_has "--list shows alpha not installed" "alpha: not installed"
out_has "--list shows beta not installed" "beta: not installed"
if grep -q no-skill-md "$WORK/out.txt"; then fail "--list shows a folder without SKILL.md"
else ok "--list skips a folder without SKILL.md"; fi

expect "check before install fails" 1 "$I" --check alpha --skills-dir "$S"
out_has "check says not installed" "not installed: $S/alpha"
expect "default is a dry run" 0 "$I" alpha --skills-dir "$S"
out_has "dry run names the link" "link: $S/alpha -> $SRC/skills/alpha"
out_has "dry run says nothing changed" "dry run: nothing changed"
if [ -e "$S/alpha" ] || [ -L "$S/alpha" ]; then fail "dry run created a link"; else ok "dry run changed nothing"; fi

expect "apply installs only the named skill" 0 "$I" --apply alpha --skills-dir "$S"
link_is "alpha is one folder link into skills/" "$S/alpha" "$SRC/skills/alpha"
if [ -e "$S/beta" ] || [ -L "$S/beta" ]; then fail "beta was installed unasked"; else ok "beta is not installed"; fi
if [ -f "$S/alpha/SKILL.md" ]; then ok "SKILL.md reachable through the link"; else fail "SKILL.md not reachable"; fi
expect "check passes after apply" 0 "$I" --check alpha --skills-dir "$S"
expect "check of an uninstalled skill fails" 1 "$I" --check alpha beta --skills-dir "$S"
expect "--list after apply" 0 "$I" --list --skills-dir "$S"
out_has "--list shows alpha installed" "alpha: installed"
out_has "--list still shows beta not installed" "beta: not installed"
expect "dry run of an installed skill" 0 "$I" alpha --skills-dir "$S"
out_has "dry run says already linked" "already linked: $S/alpha"
expect "apply twice is fine" 0 "$I" --apply alpha --skills-dir "$S"
expect "apply a second skill" 0 "$I" --apply beta --skills-dir "$S"
expect "check both" 0 "$I" --check alpha beta --skills-dir "$S"

# --- check fails after a link is removed by hand; apply repairs it
rm -- "$S/beta"
expect "check fails after one link is removed" 1 "$I" --check alpha beta --skills-dir "$S"
expect "apply puts the link back" 0 "$I" --apply beta --skills-dir "$S"
expect "check passes after repair" 0 "$I" --check alpha beta --skills-dir "$S"

# --- a link into skills/ with another target is ours and is relinked
rm -- "$S/beta"
ln -s "$SRC/skills/alpha" "$S/beta"
expect "check sees a wrong own link" 1 "$I" --check beta --skills-dir "$S"
out_has "check names the wrong link" "wrong link: $S/beta"
expect "apply relinks an own link" 0 "$I" --apply beta --skills-dir "$S"
link_is "beta points at its own folder again" "$S/beta" "$SRC/skills/beta"

# --- anything else at the name stops the run
F="$WORK/foreign"
mkdir "$F" "$F/beta" "$WORK/elsewhere"
echo "someone else's skill" > "$F/beta/SKILL.md"
ln -s "$WORK/elsewhere" "$F/alpha"
expect "apply refuses a real folder at the name" 1 "$I" --apply beta --skills-dir "$F"
expect "apply refuses a link that points elsewhere" 1 "$I" --apply alpha --skills-dir "$F"
expect "remove refuses a folder it did not make" 1 "$I" --remove beta --skills-dir "$F"
expect "remove refuses a link it did not make" 1 "$I" --remove alpha --skills-dir "$F"
expect "check reports a foreign item as failure" 1 "$I" --check beta --skills-dir "$F"
G="$WORK/mixed"
mkdir "$G" "$G/beta"
expect "one foreign name stops the whole run" 1 "$I" --apply alpha beta --skills-dir "$G"
if [ -e "$G/alpha" ] || [ -L "$G/alpha" ]; then fail "alpha was linked although the run was refused"
else ok "refused run linked nothing"; fi
if [ "$(cat "$F/beta/SKILL.md")" = "someone else's skill" ] && [ -d "$F/beta" ] && [ ! -L "$F/beta" ] &&
  [ "$(readlink "$F/alpha")" = "$WORK/elsewhere" ]; then ok "foreign items untouched"
else fail "foreign items were changed"; fi
expect "--list marks a foreign item" 0 "$I" --list --skills-dir "$F"
out_has "--list says something else is there" "beta: not installed; $F/beta is something else"

# --- a link that only looks inside skills/ (with ..) is not ours (H1)
H="$WORK/dotdot"
mkdir "$H" "$WORK/victim"
ln -s "$SRC/skills/../../victim" "$H/alpha"
expect "apply refuses a link into skills/ that leaves it with .." 1 "$I" --apply alpha --skills-dir "$H"
expect "remove refuses a link into skills/ that leaves it with .." 1 "$I" --remove alpha --skills-dir "$H"
link_is "the .. link is untouched" "$H/alpha" "$SRC/skills/../../victim"
ln -s "$SRC/skills/alpha/sub" "$H/beta"
expect "remove refuses a link deeper than skills/<name>" 1 "$I" --remove beta --skills-dir "$H"

# --- the name check itself (M3): a path-like name never reaches a link outside DIR
ln -s "$SRC/skills/alpha" "$WORK/outside"
expect "remove refuses a name with a path part" 1 "$I" --remove ../outside --skills-dir "$S"
out_has "the refusal is the name check" "not a skill name"
link_is "the link outside DIR is untouched" "$WORK/outside" "$SRC/skills/alpha"
expect "upper-case name is refused" 1 "$I" --apply Alpha --skills-dir "$S"
out_has "upper case is refused by the name check" "not a skill name"

# --- the skills-folder check itself (M3, L2)
expect "a skill folder as skills folder is refused" 1 "$I" --apply beta --skills-dir "$SRC/skills/alpha"
out_has "the refusal is the skills-folder check" "not a skills folder"
if [ -e "$SRC/skills/alpha/beta" ] || [ -L "$SRC/skills/alpha/beta" ]; then fail "a link was made inside skills/alpha"
else ok "nothing made inside skills/alpha"; fi
mkdir -p "$WORK/home/skills-home"
HOME="$WORK/home" expect "the home folder as skills folder is refused" 1 "$I" --apply alpha --skills-dir "$WORK/home"
out_has "home refusal is the skills-folder check" "not a skills folder"
expect "symlinked skills folder with a trailing slash is refused" 1 "$I" --apply alpha --skills-dir "$WORK/skills-link/"

# --- remove: only the named skills, only own links
expect "remove one skill" 0 "$I" --remove alpha --skills-dir "$S"
if [ -e "$S/alpha" ] || [ -L "$S/alpha" ]; then fail "alpha still there"; else ok "alpha link removed"; fi
link_is "beta stays after removing alpha" "$S/beta" "$SRC/skills/beta"
if [ -f "$SRC/skills/alpha/SKILL.md" ]; then ok "remove left the source alone"; else fail "remove touched the source"; fi
expect "remove when absent is fine" 0 "$I" --remove alpha --skills-dir "$S"
rm -rf -- "${SRC:?}/skills/beta"
expect "remove works for a skill gone from skills/" 0 "$I" --remove beta --skills-dir "$S"
if [ -L "$S/beta" ]; then fail "beta link still there"; else ok "beta link removed"; fi
if [ -z "$(ls -A "$S")" ]; then ok "skills folder is empty after removes"; else fail "left in $S: $(ls -A "$S")"; fi

# --- the real script lists the real skills/ (read only, temporary skills folder)
R="$WORK/real-list"
mkdir "$R"
expect "real install.sh --list runs" 0 "$REAL_SRC/install.sh" --list --skills-dir "$R"
out_has "real --list shows jreview-find" "jreview-find: not installed"

echo "$PASSES passed, $FAILS failed"
[ "$FAILS" -eq 0 ]
