#!/usr/bin/env bash
# Adds the `chief` command to the shell's start file, as docs/settings.md asks.
# For Claude Code only; another tool needs its own command body in print_block.
#
# `chief` opens a session in the chief's folder, names it "chief" and puts into the
# session's own instructions that it is the chief. Agents started by that session do
# not get these instructions, except a fork, which copies its parent (docs/settings.md). Arguments go
# on to claude: `chief --resume`.
set -euo pipefail
: "${HOME:?is not set}"

BEGIN='# >>> jero-to-n chief >>>'
END='# <<< jero-to-n chief <<<'

usage() {
  cat <<'USAGE'
Usage: install-chief.sh [--dry-run | --check] [--dir FOLDER] [--rc FILE]

  --dry-run     show what would change, change nothing
  --check       exit 0 when the installed command is up to date, 1 when it is not
  --dir FOLDER  the chief's folder (default: ~/chief)
  --rc FILE     the start file to change (default: from $SHELL, ~/.zshrc or ~/.bashrc)

Run it again after moving this repository or to change the folder. The folder is not
remembered: give --dir each time when it is not the default.
USAGE
}

die() { printf 'install-chief: %s\n' "$*" >&2; exit 2; }
note() { printf 'install-chief: %s\n' "$*" >&2; }

mode=install
dir=$HOME/chief
rc=
while [ $# -gt 0 ]; do
  case $1 in
    --dry-run) mode=dry-run ;;
    --check) mode=check ;;
    --dir) [ $# -ge 2 ] || die '--dir needs a folder'; dir=$2; shift ;;
    --rc) [ $# -ge 2 ] || die '--rc needs a file'; rc=$2; shift ;;
    -h | --help) usage; exit 0 ;;
    *) usage >&2; die "unknown argument: $1" ;;
  esac
  shift
done

if [ -z "$rc" ]; then
  case ${SHELL:-} in
    */zsh) rc=${ZDOTDIR:-$HOME}/.zshrc ;;
    */bash) rc=$HOME/.bashrc ;;
    *) die "unknown shell '${SHELL:-}'; name the start file with --rc" ;;
  esac
fi

repo=$(cd -P "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
for path in "$dir" "$rc" "$repo"; do
  case $path in
    *$'\n'*) die 'a path with a line break is not supported' ;;
    /*) ;;
    *) die "not an absolute path: $path" ;;
  esac
done
[ -f "$repo/docs/chief.md" ] || die "docs/chief.md not found in $repo"
[ ! -e "$dir" ] || [ -d "$dir" ] || die "not a folder: $dir"
if [ -e "$rc" ]; then
  [ -f "$rc" ] || die "not a regular file: $rc"
  [ -r "$rc" ] || die "cannot read $rc"
  [ "$mode" != install ] || [ -w "$rc" ] || die "cannot write $rc"
elif [ -L "$rc" ]; then
  die "the link points nowhere: $rc"
elif [ ! -d "$(dirname "$rc")" ]; then
  die "folder not found: $(dirname "$rc")"
fi

# Quotes a string for zsh and bash.
quote() {
  local s
  # bash drops -e inside $(quote ...), so pass a failure on by hand.
  s=$(printf '%s' "$1" | LC_ALL=C sed "s/'/'\\\\''/g") || return
  printf "'%s'" "$s"
}

print_block() {
  local text folder
  text="The user started this session as the chief. Before anything else, read $repo/AGENTS.md and $repo/docs/chief.md, and follow them."
  # Quoted before the text below, so that a failure stops the script.
  folder=$(quote "$dir")
  text=$(quote "$text")
  cat <<BLOCK
$BEGIN
# Written by $repo/scripts/install-chief.sh. Change it there, not here.
unalias chief 2> /dev/null || :
chief() {
  (
    cd $folder || exit 1
    claude --name chief --append-system-prompt $text "\$@"
  )
}
$END
BLOCK
}

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
if [ -e "$rc" ]; then cat "$rc" > "$tmp/old"; else : > "$tmp/old"; fi
print_block > "$tmp/block"

# Prints the numbers of the lines in the old file that are exactly $1.
lines_of() { { LC_ALL=C grep -anxF -- "$1" "$tmp/old" || true; } | cut -d: -f1; }

# The file must hold no block, or exactly one that is complete. What is around the block is
# copied as bytes with head and tail, so that unusual content is not changed.
first=$(lines_of "$BEGIN")
last=$(lines_of "$END")
: > "$tmp/above"
: > "$tmp/below"
case $first:$last in
  :)
    cat "$tmp/old" > "$tmp/above"
    if [ -s "$tmp/old" ]; then
      [ "$(tail -c 1 "$tmp/old" | wc -l)" -eq 1 ] || echo >> "$tmp/above"
      echo >> "$tmp/above"
    fi
    ;;
  *$'\n'* | :* | *:) die "the chief block in $rc is damaged; repair or remove it by hand" ;;
  *)
    [ "$first" -lt "$last" ] || die "the chief block in $rc is damaged; repair or remove it by hand"
    [ "$first" -eq 1 ] || head -n "$((first - 1))" "$tmp/old" > "$tmp/above"
    tail -n "+$((last + 1))" "$tmp/old" > "$tmp/below"
    ;;
esac
cat "$tmp/above" "$tmp/block" "$tmp/below" > "$tmp/new"

# Another definition of the same name would win or be hidden, so do not guess.
if cat "$tmp/above" "$tmp/below" | LC_ALL=C grep -anE '^[[:space:]]*((function[[:space:]]+)?chief[[:space:]]*\(\)|function[[:space:]]+chief([[:space:]]|$)|alias[[:space:]](.*[[:space:]])?chief=)' >&2; then
  die "$rc already defines chief (above); remove that first"
fi

if [ "$mode" = check ]; then
  if cmp -s "$tmp/old" "$tmp/new" && [ -d "$dir" ]; then echo "up to date: $rc"; exit 0; fi
  echo "not up to date: $rc"
  exit 1
fi

command -v claude > /dev/null || note 'claude was not found in PATH; chief works only after it is installed'
if [ "$rc" = "$HOME/.bashrc" ] && [ "$(uname)" = Darwin ] && ! grep -qs bashrc "$HOME/.bash_profile" "$HOME/.profile"; then
  note 'on macOS bash reads ~/.bash_profile in a new window; make it load ~/.bashrc'
fi

if [ "$mode" = dry-run ]; then
  [ -d "$dir" ] || echo "would create the folder $dir"
  if cmp -s "$tmp/old" "$tmp/new"; then echo "no change in $rc"; else
    echo "would change $rc:"
    diff -a -u "$tmp/old" "$tmp/new" | tail -n +3 || true
  fi
  exit 0
fi

source_line="source $(quote "$rc")"
mkdir -p "$dir"
if cmp -s "$tmp/old" "$tmp/new"; then echo "already up to date: $rc"; exit 0; fi
if [ -e "$rc" ]; then
  backup=$(mktemp "$rc.before-chief-$(date +%Y%m%d-%H%M%S).XXXXXX")
  cat "$rc" > "$backup"
  echo "backup: $backup"
fi
# Written through the file, so that a linked start file stays a link and keeps its mode. That is not
# one step: when it breaks off, the backup named above is the way back.
cat "$tmp/new" > "$rc" || die "$rc was not written whole${backup:+; the old text is in $backup}"
echo "changed: $rc"
echo "Open a new terminal, or run: $source_line"
