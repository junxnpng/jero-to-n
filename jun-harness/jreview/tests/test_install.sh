#!/usr/bin/env bash
# Tests of ../install.sh against a throwaway skills folder. Never touches a real home.
# usage: test_install.sh
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd -P)"
SRC="$(dirname "$HERE")"
INSTALL="$SRC/install.sh"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/jreview-install-test.XXXXXX")"
trap 'rm -rf -- "$WORK"' EXIT

FAILS=0
ok() { echo "ok: $1"; }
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

S="$WORK/skills"
mkdir "$S"

expect "check before install reports not installed" 1 "$INSTALL" --check --skills-dir "$S"
expect "default is a dry run" 0 "$INSTALL" --skills-dir "$S"
if [ -e "$S/jreview" ]; then fail "dry run created the target"; else ok "dry run changed nothing"; fi

expect "apply installs" 0 "$INSTALL" --apply --skills-dir "$S"
expect "check after install passes" 0 "$INSTALL" --check --skills-dir "$S"
if [ "$(readlink "$S/jreview/SKILL.md")" = "$SRC/SKILL.md" ]; then ok "SKILL.md links to the source"
else fail "SKILL.md link is wrong"; fi
if [ -d "$S/jreview" ] && [ ! -L "$S/jreview" ]; then ok "target is a real folder"
else fail "target is not a real folder"; fi
for left_out in spec.md plan.md README.md tests install.sh; do
  if [ -e "$S/jreview/$left_out" ]; then fail "$left_out was installed"; else ok "$left_out is left out"; fi
done
if python3 "$S/jreview/bin/check_findings.py" "$SRC/tests/fixtures/findings-7.8.json" > /dev/null; then
  ok "checker runs through the installed path"
else fail "checker does not run through the installed path"; fi

expect "apply twice is fine" 0 "$INSTALL" --apply --skills-dir "$S"

rm -- "$S/jreview/roles"
expect "check sees a missing link" 1 "$INSTALL" --check --skills-dir "$S"
expect "apply repairs a missing link" 0 "$INSTALL" --apply --skills-dir "$S"
expect "check passes after repair" 0 "$INSTALL" --check --skills-dir "$S"

touch "$S/jreview/stranger.txt"
expect "check sees an unknown item" 1 "$INSTALL" --check --skills-dir "$S"
expect "remove refuses with an unknown item" 1 "$INSTALL" --remove --skills-dir "$S"
if [ -L "$S/jreview/SKILL.md" ]; then ok "refused remove changed nothing"; else fail "refused remove removed links"; fi
rm -- "$S/jreview/stranger.txt"

expect "remove uninstalls" 0 "$INSTALL" --remove --skills-dir "$S"
if [ -e "$S/jreview" ]; then fail "target still exists after remove"; else ok "target is gone"; fi
expect "remove when absent is fine" 0 "$INSTALL" --remove --skills-dir "$S"

F="$WORK/foreign"
mkdir "$F" "$F/jreview"
echo "someone else's skill" > "$F/jreview/SKILL.md"
expect "apply refuses a folder it did not create" 1 "$INSTALL" --apply --skills-dir "$F"
expect "remove refuses a folder it did not create" 1 "$INSTALL" --remove --skills-dir "$F"
if [ "$(cat "$F/jreview/SKILL.md")" = "someone else's skill" ]; then ok "foreign folder untouched"
else fail "foreign folder was changed"; fi

L="$WORK/linked"
mkdir "$L"
ln -s "$F/jreview" "$L/jreview"
expect "apply refuses a target that is a symlink" 1 "$INSTALL" --apply --skills-dir "$L"

expect "relative skills folder is refused" 1 "$INSTALL" --apply --skills-dir relative/path
expect "missing skills folder is refused" 1 "$INSTALL" --apply --skills-dir "$WORK/none"
expect "unknown option prints usage" 2 "$INSTALL" --bogus

if [ "$FAILS" -gt 0 ]; then echo "$FAILS failed" >&2; exit 1; fi
echo "all passed"
