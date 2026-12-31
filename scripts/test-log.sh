#!/usr/bin/env bash
# shellcheck disable=SC2016 # text for another shell
# Tests log.sh with a log in a temporary folder. Never writes to the real one. Needs jq.
set -euo pipefail

# Without LOG_BASH, test with the first bash in PATH and with the system's own, which is 3.2 on macOS.
if [ -z "${LOG_BASH:-}" ]; then
  for b in "$(command -v bash)" /bin/bash; do
    echo "== script run by $b ($("$b" -c 'echo "$BASH_VERSION"'))"
    LOG_BASH=$b "$b" "$0"
    [ "$b" != /bin/bash ] || break
  done
  exit 0
fi

here=$(cd -P "$(dirname "${BASH_SOURCE[0]}")" && pwd)
script=$here/log.sh
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export LOG_FILE=$tmp/history/log.jsonl
from=claude:1a2b3c4d@mac-mini
fails=0

ok() { if "${@:2}"; then echo "ok    $1"; else echo "FAIL  $1"; fails=$((fails + 1)); fi; }
log() { "$LOG_BASH" "$script" "$@" 2> "$tmp/err"; }
not() { ! "$@"; }
# last FIELD VALUE: whether the last line is JSON whose field has this value.
last() { [ "$(tail -n 1 "$LOG_FILE" | jq -r --arg f "$1" '.[$f] // "none"')" = "$2" ]; }
lines() { [ "$(wc -l < "$LOG_FILE")" -eq "$1" ]; }
# refused WORDS ARGUMENT...: fails with these words and adds no line.
refused() {
  local words=$1 before; shift
  before=$(cat "$LOG_FILE")
  ! log "$@" && grep -qF -- "$words" "$tmp/err" && [ "$(cat "$LOG_FILE")" = "$before" ]
}

echo '-- a line'
ok 'goes into a new file' log 1228-login-bug asked "$from" 'User: fix the login → started'
ok 'that only the user can read' [ -n "$(find "$LOG_FILE" -perm 600)" ]
ok 'has the time' grep -qE '^\{"time":"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}",' "$LOG_FILE"
ok 'has the job' last job 1228-login-bug
ok 'has the step' last step asked
ok 'has the text' last what 'User: fix the login → started'
ok 'has the source' last source "$from"
ok 'has no branch when none is given' last branch none
ok 'is added after the first' log --branch my-app:fix/1228-login-bug 1228-login-bug pr-open 'claude:1a2b3c4d>claude:5e6f7a8b@mac-mini' link
ok 'has the branch' last branch my-app:fix/1228-login-bug
ok 'keeps the first' lines 2

echo '-- the text'
odd=$'a "quote" | \\back\\n $HOME `x` & it\'s\ttab\nsecond line\r 한글'
ok 'is taken with every character' log 1228-login-bug note "$from" "$odd"
ok 'and comes back the same' last what "$odd"
ok 'on one line' lines 3
printf '%s\n' "$odd" | log 1228-login-bug note "$from" -
ok 'also from the standard input' last what "$odd"
printf '{"cut' >> "$LOG_FILE"
ok 'after a line that was cut off' log - note "$from" whole
ok 'stays whole' last what whole

echo '-- the command in docs/history.md that lists the unfinished jobs'
log 1228-other "done" "$from" finished
command=$(sed -n '/^jq /,/^```/p' "$here/../docs/history.md" | sed -e '$d' -e 's|~/chief/history/log.jsonl|"$LOG_FILE"|')
ok 'is there' [ -n "$command" ]
eval "$command" > "$tmp/open" 2> /dev/null || :
ok 'lists the one, also with a broken line in the log' [ "$(cut -d ' ' -f 1-3 "$tmp/open")" = '1228-login-bug  pr-open' ]

echo '-- many at the same moment'
long=$(printf '%3000s' '' | tr ' ' x)
before=$(wc -l < "$LOG_FILE")
for i in 1 2 3 4 5 6 7 8 9 10 11 12; do log 1228-login-bug note "$from" "$i $long" & done
wait
ok 'all lines are there' lines $((before + 12))
ok 'and whole' [ "$(tail -n 12 "$LOG_FILE" | jq -r '.what | length' | awk '$1 > 3000' | wc -l)" -eq 12 ]
ok 'and the lock is gone' [ ! -e "$LOG_FILE.lock" ]
if [ "$(id -u)" = 0 ]; then
  echo 'skip  a folder that cannot be written: root can write everywhere'
else
  chmod 500 "$tmp/history"
  ok 'a folder that cannot be written is named at once' refused 'cannot write to the folder' 1228-login-bug note "$from" x
  chmod 700 "$tmp/history"
fi

echo '-- refused, with nothing added'
ok 'a wrong step' refused 'not a step: finished' 1228-login-bug finished "$from" x
ok 'a part of a step' refused 'not a step: pr' 1228-login-bug pr "$from" x
ok 'a job without a date' refused 'not a job name' login-bug asked "$from" x
ok 'a job that is no branch name' refused 'not a job name' '1228-login bug' asked "$from" x
ok 'a step without its job' refused 'needs a job' - "done" "$from" x
ok 'a chief line with a job' refused 'belongs to no job' 1228-login-bug chief "$from" x
ok 'an open PR without a branch' refused 'needs --branch' 1228-login-bug pr-open "$from" x
ok 'a branch without its repository' refused 'not a branch' --branch 1228-login-bug 1228-login-bug built "$from" x
ok 'the word none as a branch' refused 'not a branch' --branch none 1228-login-bug built "$from" x
ok 'an empty branch' refused 'not a branch' --branch '' 1228-login-bug built "$from" x
ok 'a text that is not UTF-8' refused 'not valid UTF-8' 1228-login-bug note "$from" $'bad \xff byte'
ok 'a wrong source' refused 'not a source' 1228-login-bug asked claude x
ok 'an empty text' refused 'nothing to write' 1228-login-bug asked "$from" ' '
ok 'a control character' refused 'control character' 1228-login-bug asked "$from" $'\033[31m'
LOG_FILE=$tmp not log 1228-login-bug note "$from" x
ok 'a folder as the log' grep -qF 'the log is a folder' "$tmp/err"
ok 'a missing argument' refused 'Usage' 1228-login-bug asked "$from"

if [ "$fails" != 0 ]; then echo "$fails failed"; exit 1; fi
echo 'all passed'
