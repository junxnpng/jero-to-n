#!/usr/bin/env bash
# Tests with-secret.sh with a made-up file of secrets. Never reads the real one.
# shellcheck disable=SC2016 # text for another shell
set -euo pipefail

# Without SECRET_BASH, test with the first bash in PATH and with the system's own, which is 3.2 on macOS.
if [ -z "${SECRET_BASH:-}" ]; then
  for b in "$(command -v bash)" /bin/bash; do
    echo "== script run by $b ($("$b" -c 'echo "$BASH_VERSION"'))"
    SECRET_BASH=$b "$b" "$0"
    [ "$b" != /bin/bash ] || break
  done
  exit 0
fi

here=$(cd -P "$(dirname "${BASH_SOURCE[0]}")" && pwd)
script=$here/with-secret.sh
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
fails=0

ok() { if "${@:2}"; then echo "ok    $1"; else echo "FAIL  $1"; fails=$((fails + 1)); fi; }
not() { ! "$@"; }
has() { grep -qF -- "$2" "$tmp/$1"; }
is() { [ "$(cat "$tmp/$1")" = "$2" ]; }
# exits STATUS ARGUMENT...: runs the script; its output goes to out, its errors to err.
exits() { local want=$1 got=0; shift; "$SECRET_BASH" "$script" "$@" > "$tmp/out" 2> "$tmp/err" || got=$?; [ "$got" = "$want" ]; }

export SECRETS_FILE=$tmp/tokens
cat > "$SECRETS_FILE" <<'TOKENS'
export FIRST_TOKEN='first-value!$x'
export SECOND_TOKEN="second-value"
export SAME_TOKEN="$SECOND_TOKEN"
export LONGER_TOKEN=second-value-and-more
export EMPTY_TOKEN=
export KEY_TOKEN='key-line-one
key-line-two'
this-line-is-broken broken-value
echo printed-by-the-file
TOKENS
echo "export OWN_TOKEN=own-value-$$" >> "$SECRETS_FILE" # of this run alone: another run shows its values in the process list
chmod 600 "$SECRETS_FILE"
export NOT_IN_FILE=from-the-caller

echo '-- the command'
ok 'gets the value' exits 0 FIRST_TOKEN -- sh -c '[ "$FIRST_TOKEN" = "first-value!\$x" ]'
ok 'gets a value that refers to another' exits 0 SAME_TOKEN -- sh -c '[ "$SAME_TOKEN" = second-value ]'
ok 'gets a value of several lines' exits 0 KEY_TOKEN -- sh -c '[ "$(printf "%s\n" "$KEY_TOKEN" | wc -l)" -eq 2 ]'
ok 'gets no other secret' exits 0 FIRST_TOKEN -- sh -c '[ -z "${SECOND_TOKEN:-}" ]'
ok 'keeps its status' exits 7 FIRST_TOKEN -- sh -c 'exit 7'
ok 'that does not exist gives 127' exits 127 FIRST_TOKEN -- no-such-command-here
echo typed | "$SECRET_BASH" "$script" FIRST_TOKEN -- cat > "$tmp/out"
ok 'gets the input' is out typed
ok 'keeps its arguments whole' exits 0 FIRST_TOKEN -- printf '<%s>' 'a  b' '*'
ok 'as given' is out '<a  b><*>'

echo '-- the output'
ok 'exits 0' exits 0 FIRST_TOKEN SECOND_TOKEN -- sh -c 'echo "a $FIRST_TOKEN b $SECOND_TOKEN c $FIRST_TOKEN d"; echo "e $FIRST_TOKEN" >&2'
ok 'hides every value' is out 'a *** b *** c *** d'
ok 'hides them in the errors too, and keeps the two apart' is err 'e ***'
ok 'hides a longer value whole' exits 0 SECOND_TOKEN LONGER_TOKEN -- sh -c 'echo "$LONGER_TOKEN"'
ok 'and not only its start' is out '***'
ok 'hides every line of a value' exits 0 KEY_TOKEN -- sh -c 'echo "$KEY_TOKEN"'
ok 'also the second' not has out key-line
ok 'can list the processes' exits 0 OWN_TOKEN -- sh -c 'ps -Ao args= | sed s/own-/OWN-/'
ok 'among them the script' has out with-secret.sh
ok 'no value is among their arguments' not has out "OWN-value-$$"
# The command goes on only after its first line came through; it gives up after ten seconds.
"$SECRET_BASH" "$script" FIRST_TOKEN -- sh -c 'echo early; i=0
  until [ -e "$1" ] || [ "$i" = 100 ]; do sleep 0.1; i=$((i + 1)); done; echo "$i"' sh "$tmp/seen" \
  | { read -r line; [ "$line" != early ] || : > "$tmp/seen"; cat; } > "$tmp/out"
ok 'comes line by line, while the command runs' not is out 100
mkdir "$tmp/bin"
awk=$(command -v awk)
cat > "$tmp/bin/awk" <<STUB
#!/bin/sh
[ "\$1 \$2" != '-W version' ] || { echo mawk 1.3.4; exit; }
[ "\$1 \$2" = '-W interactive' ] || exit 1
shift 2
exec "$awk" "\$@"
STUB
chmod +x "$tmp/bin/awk"
PATH=$tmp/bin:$PATH exits 0 FIRST_TOKEN -- sh -c 'echo "a $FIRST_TOKEN"' || :
ok 'mawk is told to read line by line' is out 'a ***'
"$SECRET_BASH" -x "$script" FIRST_TOKEN -- true > "$tmp/out" 2>&1
ok 'tracing the script shows no value' not has out first-value

echo '-- a name without a value'
ok 'is refused' exits 125 FIRST_TOKEN NOT_THERE EMPTY_TOKEN -- touch "$tmp/ran"
ok 'is named' has err 'not set: NOT_THERE EMPTY_TOKEN'
ok 'and the command does not run' [ ! -e "$tmp/ran" ]
ok 'is not taken from the caller' exits 125 NOT_IN_FILE -- true
ok 'nor from the shell itself' exits 125 HOME PATH PWD SHLVL -- true
ok 'and all of them are named' has err 'not set: HOME PATH PWD SHLVL'

echo '-- check'
ok 'exits 0 when all are there' exits 0 --check FIRST_TOKEN SECOND_TOKEN
ok 'says so without the value' is out "FIRST_TOKEN: set
SECOND_TOKEN: set"
ok 'exits 1 when one is missing' exits 1 --check FIRST_TOKEN NOT_THERE
ok 'and says which' has out 'NOT_THERE: not set'
ok 'shows nothing that the file prints or breaks on' not grep -qE 'broken|printed-by' "$tmp/out" "$tmp/err"

echo '-- a file that turns on tracing'
{ cat "$SECRETS_FILE"; echo 'set -xv'; } > "$tmp/tracing"
chmod 600 "$tmp/tracing"
SECRETS_FILE=$tmp/tracing exits 0 --check FIRST_TOKEN || :
ok 'still has the value' is out 'FIRST_TOKEN: set'
ok 'and the check shows no value' not has err first-value
SECRETS_FILE=$tmp/tracing exits 0 FIRST_TOKEN -- true || :
ok 'nor does a command' [ ! -s "$tmp/err" ]
echo 'export BASH_XTRACEFD=1' >> "$tmp/tracing"
SECRETS_FILE=$tmp/tracing exits 0 FIRST_TOKEN -- sh -c '[ "$FIRST_TOKEN" = "first-value!\$x" ] && echo right' || :
ok 'and a trace among the values does not change them' is out right

echo '-- arguments and the file'
ok 'help exits 0' exits 0 --help
ok 'no name is refused' exits 125 -- true
ok 'no command is refused' exits 125 FIRST_TOKEN --
ok 'a missing -- is refused' exits 125 FIRST_TOKEN true
ok '--check with a command is refused' exits 125 --check FIRST_TOKEN -- true
chmod 644 "$SECRETS_FILE"
ok 'a file that others can read is refused' exits 125 FIRST_TOKEN -- true
ok 'with the way to fix it' has err 'chmod 600'
SECRETS_FILE=$tmp/missing
ok 'a missing file is refused' exits 125 FIRST_TOKEN -- true

if [ "$fails" != 0 ]; then echo "$fails failed"; exit 1; fi
echo 'all passed'
