#!/usr/bin/env bash
# Tests install-chief.sh in a temporary home folder with a stand-in for claude.
# shellcheck disable=SC2016,SC2119,SC2120 # text for other shells; install takes optional arguments
set -euo pipefail

# Without INSTALL_BASH, test with the first bash in PATH and with the system's own, which is 3.2 on macOS.
if [ -z "${INSTALL_BASH:-}" ]; then
  for b in "$(command -v bash)" /bin/bash; do
    echo "== installer run by $b ($("$b" -c 'echo "$BASH_VERSION"'))"
    INSTALL_BASH=$b "$b" "$0"
    [ "$b" != /bin/bash ] || break
  done
  exit 0
fi

here=$(cd -P "$(dirname "${BASH_SOURCE[0]}")" && pwd)
repo=$(dirname "$here")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
unset ZDOTDIR
fails=0

ok() { if "${@:2}"; then echo "ok    $1"; else echo "FAIL  $1"; fails=$((fails + 1)); fi; }
not() { ! "$@"; }
exits() { local want=$1 got=0; shift; "$@" > "$tmp/out" 2>&1 || got=$?; [ "$got" = "$want" ]; }
blocks() { grep -c '>>> jero-to-n chief >>>' "$1" || true; }
fresh() { HOME=$tmp/$1; mkdir -p "$HOME"; export HOME; }
install() { "$INSTALL_BASH" "$here/install-chief.sh" "$@"; }

mkdir "$tmp/bin"
cat > "$tmp/bin/claude" <<'STUB'
#!/bin/sh
pwd
for a in "$@"; do printf '<%s>\n' "$a"; done
STUB
chmod +x "$tmp/bin/claude"
PATH=$tmp/bin:$PATH

run_chief() { "$1" -c '. "$1"; chief --resume "a b"' _ "$2"; }

want() { # the output chief must give for `chief --resume "a b"` with the folder $1
  printf '%s\n' "$1" '<--name>' '<chief>' '<--append-system-prompt>' \
    "<The user started this session as the chief. Before anything else, read $repo/AGENTS.md and $repo/docs/chief.md, and follow them.>" \
    '<--resume>' '<a b>'
}

for shell in zsh bash; do
  command -v "$shell" > /dev/null || { echo "skip  $shell is not installed"; continue; }
  fresh "$shell"
  HOME=$(cd -P "$HOME" && pwd)
  export SHELL=/bin/$shell
  rc=$HOME/.${shell}rc
  printf 'export KEEP=1' > "$rc" # no line break at the end
  chmod 600 "$rc"
  cp "$rc" "$tmp/before"

  ok "$shell: check fails before" exits 1 install --check
  ok "$shell: dry run succeeds" exits 0 install --dry-run
  ok "$shell: dry run changes nothing" cmp -s "$rc" "$tmp/before"
  ok "$shell: dry run creates no folder" not test -e "$HOME/chief"
  ok "$shell: install succeeds" exits 0 install
  ok "$shell: check passes after" exits 0 install --check
  rmdir "$HOME/chief"
  ok "$shell: check fails without the folder" exits 1 install --check
  mkdir "$HOME/chief"
  ok "$shell: earlier content is kept" grep -qx 'export KEEP=1' "$rc"
  ok "$shell: mode is kept" test -n "$(find "$rc" -perm 600)"
  ok "$shell: backup equals the old file" cmp -s "$HOME"/."${shell}"rc.before-chief-* "$tmp/before"
  want "$HOME/chief" > "$tmp/want"
  run_chief "$shell" "$rc" > "$tmp/got"
  ok "$shell: chief starts claude as asked" cmp -s "$tmp/want" "$tmp/got"

  cp "$rc" "$tmp/first"
  ok "$shell: second install succeeds" exits 0 install
  ok "$shell: second install changes nothing" cmp -s "$rc" "$tmp/first"

  echo 'export AFTER=1' >> "$rc"
  odd="$HOME/it's \$odd \"dir\""
  ok "$shell: another folder is accepted" exits 0 install --dir "$odd"
  ok "$shell: still one block" test "$(blocks "$rc")" = 1
  ok "$shell: content after the block is kept" test "$(tail -n 1 "$rc")" = 'export AFTER=1'
  want "$odd" > "$tmp/want"
  run_chief "$shell" "$rc" > "$tmp/got"
  ok "$shell: odd characters in the folder work" cmp -s "$tmp/want" "$tmp/got"
done

# Every byte around the block must stay as it was, also in content that text tools change.
fresh bytes
export SHELL=/bin/zsh
rc=$HOME/.zshrc
printf 'a\\b $x `y` %%s\ncrlf\r\nnul "a\0b"; tail\nnot utf-8 \377\376\n\n\n' > "$tmp/head"
printf '\nc\0d \377\r\n\\n no line break at the end' > "$tmp/tail"
same_head() { head -c "$(wc -c < "$tmp/head")" "$rc" | cmp -s - "$tmp/head"; }
same_tail() { tail -c "$(wc -c < "$tmp/tail")" "$rc" | cmp -s - "$tmp/tail"; }
size() { wc -c < "$1" | tr -d ' '; }
cp "$tmp/head" "$rc"
ok 'odd bytes: install succeeds' exits 0 install
ok 'odd bytes: everything above is kept' same_head
block=$(($(size "$rc") - $(size "$tmp/head")))
cat "$tmp/tail" >> "$rc"
cp "$rc" "$tmp/first"
ok 'odd bytes: replacing by the same block changes nothing' exits 0 install
ok 'odd bytes: the file is the same' cmp -s "$rc" "$tmp/first"
ok 'odd bytes: replacing by another block succeeds' exits 0 install --dir "$HOME/chieg"
ok 'odd bytes: everything above is still kept' same_head
ok 'odd bytes: everything below is kept' same_tail
ok 'odd bytes: only the block is between them' test "$(size "$rc")" = "$(($(size "$tmp/head") + block + $(size "$tmp/tail")))"

fresh only
install > /dev/null
cp "$HOME/.zshrc" "$tmp/first"
ok 'block on the first line: replaced' exits 0 install --dir "$HOME/other"
ok 'block on the first line: still one' test "$(blocks "$HOME/.zshrc")" = 1
ok 'block on the first line: put back as it was' exits 0 install
ok 'block on the first line: the same file' cmp -s "$HOME/.zshrc" "$tmp/first"

fresh readonly
echo 'export KEEP=1' > "$HOME/.zshrc"
chmod 400 "$HOME/.zshrc"
if [ "$(id -u)" != 0 ]; then
  ok 'refuses a read-only start file' exits 2 install
  ok 'and leaves nothing behind' test "$(ls -A "$HOME")" = .zshrc
fi

for shell in zsh bash; do
  command -v "$shell" > /dev/null || continue
  fresh "alias-$shell"
  HOME=$(cd -P "$HOME" && pwd)
  export SHELL=/bin/$shell
  echo "alias chief='echo mine'" > "$HOME/other"
  printf 'if [ -n "${BASH_VERSION:-}" ]; then shopt -s expand_aliases; fi\n. "$HOME/other"\n' > "$HOME/.${shell}rc"
  install > /dev/null
  want "$HOME/chief" > "$tmp/want"
  run_chief "$shell" "$HOME/.${shell}rc" > "$tmp/got" 2>&1 || true
  ok "$shell: an alias from a loaded file does not break it" cmp -s "$tmp/want" "$tmp/got"
done

fresh none
export SHELL=/bin/zsh
ok 'missing start file is created' exits 0 install
ok 'nothing to back up then' not ls "$HOME"/.zshrc.before-chief-* 2> /dev/null

fresh note
export SHELL=/bin/bash
note='on macOS bash reads ~/.bash_profile'
has_note() { grep -qF "$note" "$tmp/out"; }
if [ "$(uname)" = Darwin ]; then
  ok 'bash on macOS: dry run succeeds' exits 0 install --dry-run
  ok 'bash on macOS: says which file is read' has_note
  echo '. ~/.bashrc' > "$HOME/.bash_profile"
  ok 'bash on macOS: dry run succeeds again' exits 0 install --dry-run
  ok 'bash on macOS: not when that file loads ~/.bashrc' not has_note
fi
export SHELL=/bin/zsh

fresh link
echo 'export KEEP=1' > "$HOME/real"
ln -s real "$HOME/.zshrc"
ok 'linked start file: install succeeds' exits 0 install
ok 'linked start file stays a link' test -L "$HOME/.zshrc"
ok 'linked start file: the target has the block' test "$(blocks "$HOME/real")" = 1

for line in 'chief() { echo mine; }' 'function chief { echo mine; }' "alias chief='echo mine'" "alias ll=ls chief='echo mine'"; do
  fresh clash
  printf '%s\n' "$line" > "$HOME/.zshrc"
  ok "refuses beside: $line" exits 2 install
  ok 'and changes nothing' test "$(cat "$HOME/.zshrc")" = "$line"
done

b='# >>> jero-to-n chief >>>'
e='# <<< jero-to-n chief <<<'
for lines in "$b" "$e" "$e $b" "$b $b $e" "$b $e $b $e"; do
  fresh broken
  printf '%s\n' "$lines" | sed 's/ #/\
#/g' > "$HOME/.zshrc"
  cp "$HOME/.zshrc" "$tmp/before"
  ok "refuses damaged markers: $lines" exits 2 install
  ok 'and changes nothing' cmp -s "$HOME/.zshrc" "$tmp/before"
done

# A folder name that is not UTF-8 is only shown, because macOS cannot create one.
fresh quoting
export SHELL=/bin/zsh
odd=$HOME/$(printf "a\\377'b")
ok 'a folder that is not utf-8: dry run succeeds' exits 0 env LC_ALL=en_US.UTF-8 "$INSTALL_BASH" "$here/install-chief.sh" --dry-run --dir "$odd"
printf "cd '%s/a\\377'\\\\''b' || exit 1" "$HOME" > "$tmp/want"
ok 'a folder that is not utf-8: quoted byte for byte' env LC_ALL=C grep -aqF -f "$tmp/want" "$tmp/out"

echo 'export KEEP=1' > "$HOME/.zshrc"
cp "$HOME/.zshrc" "$tmp/before"
mkdir "$tmp/bad-sed"
printf '#!/bin/sh\nexit 1\n' > "$tmp/bad-sed/sed"
chmod +x "$tmp/bad-sed/sed"
ok 'stops when quoting fails' exits 1 env PATH="$tmp/bad-sed:$PATH" "$INSTALL_BASH" "$here/install-chief.sh"
ok 'and changes nothing' cmp -s "$HOME/.zshrc" "$tmp/before"
ok 'and creates nothing' test "$(ls -A "$HOME")" = .zshrc

# A disk that is full, for example: the last step cannot read the new text, or write it.
fresh broken-off
echo 'export KEEP=1' > "$HOME/.zshrc"
mkdir "$tmp/bad-cat"
printf '#!/bin/sh\ncase $1 in */new) exit 1 ;; esac\nexec /bin/cat "$@"\n' > "$tmp/bad-cat/cat"
chmod +x "$tmp/bad-cat/cat"
ok 'stops when the start file cannot be written whole' exits 2 env PATH="$tmp/bad-cat:$PATH" "$INSTALL_BASH" "$here/install-chief.sh"
ok 'and names the backup' grep -qF "the old text is in $HOME/.zshrc.before-chief-" "$tmp/out"
ok 'which holds the old text' grep -qx 'export KEEP=1' "$HOME"/.zshrc.before-chief-*

fresh refuse
SHELL=/bin/fish ok 'refuses an unknown shell' exits 2 install
ok 'refuses a relative folder' exits 2 install --dir chief
ok 'refuses an unknown argument' exits 2 install --force
ok 'nothing was written' test -z "$(ls -A "$HOME")"

echo
if [ "$fails" = 0 ]; then echo 'all passed'; else echo "$fails failed"; exit 1; fi
