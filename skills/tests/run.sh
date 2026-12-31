#!/usr/bin/env bash
# Runs the tests of all skills side by side, without calling a model. About a minute on 12 cores.
#
# usage: skills/tests/run.sh [part of a name]...     such as: skills/tests/run.sh jreview intake
#
# Needs Python 3.11 or newer and git. jverify-* also needs Go, gitleaks, gremlins, staticcheck and
# govulncheck; jreview needs pytest for python3; making-slides needs the Python of its settings. A
# suite that cannot run says "skipped", and that is not a pass. A single test that a suite left out
# is named under it; it does not change the exit code.
# Exit code: 0 all passed, 1 a suite failed, 77 none failed and at least one was skipped.
set -euo pipefail

here=$(cd -P "$(dirname "${BASH_SOURCE[0]}")" && pwd)
skills=$(dirname "$here")
export PYTHONDONTWRITEBYTECODE=1
export PATH=$PATH:${GOPATH:-$HOME/go}/bin

python=
for p in python3 python3.13 python3.12 python3.11; do
  if "$p" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2> /dev/null; then python=$p; break; fi
done
[ -n "$python" ] || { echo "needs Python 3.11 or newer" >&2; exit 1; }

logs=$(mktemp -d)
names=()
pids=()

# suite NAME COMMAND...: starts it in the background when it was asked for.
suite() {
  local name=$1 want=$asked part
  shift
  for part in ${parts[@]+"${parts[@]}"}; do case "$name" in *"$part"*) want=yes ;; esac; done
  [ "$want" = yes ] || return 0
  # A temporary folder of its own: some tests check that nothing is left in it.
  mkdir "$logs/tmp-$name"
  TMPDIR=$logs/tmp-$name "$@" > "$logs/$name" 2>&1 < /dev/null &
  names+=("$name")
  pids+=($!)
}

parts=("$@")
asked=no
[ $# -gt 0 ] || asked=yes

suite skills "$python" "$here/test_skills.py"
suite jreview bash "$skills/jreview/tests/run.sh" unit
suite making-slides bash "$skills/making-slides/tests/run.sh"
# The number is into how many parts a slow suite is split.
for line in acceptance:1 grade:1 intake:2 mutation:3 review:1 run:2 static:2 tests:2; do
  name=jverify-${line%:*}
  count=${line#*:}
  for ((i = 1; i <= count; i++)); do
    suite "$name-$i" "$python" "$here/shard.py" "$skills/$name/tests" "$i" "$count"
  done
done
[ "${#names[@]}" -gt 0 ] || { echo "no suite has such a name: $*" >&2; exit 1; }

failed=0
skipped=0
for i in "${!names[@]}"; do
  rc=0
  wait "${pids[$i]}" || rc=$?
  case $rc in
    0) echo "ok       ${names[$i]}: $(grep -E '^Ran |^OK|passed' "$logs/${names[$i]}" | tr '\n' ' ')"
       grep -E '^SKIPPED' "$logs/${names[$i]}" | sed 's/^/         /' || true ;;
    77) echo "skipped  ${names[$i]}: $(tail -n 1 "$logs/${names[$i]}")"; skipped=1 ;;
    *) echo "FAIL     ${names[$i]}: $logs/${names[$i]}"; tail -n 15 "$logs/${names[$i]}"; failed=1 ;;
  esac
done
echo "logs: $logs"
[ "$failed" -eq 0 ] || exit 1
[ "$skipped" -eq 0 ] || exit 77
