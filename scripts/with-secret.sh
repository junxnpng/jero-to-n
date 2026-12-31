#!/usr/bin/env bash
set +x # First of all, so that `bash -x` does not show the values.
# Runs one command with only the named secrets in its environment, and hides their values in
# what it prints. For docs/secrets.md. Linux and macOS.
#
# The values are read from a shell file with lines such as: export HF_TOKEN='...'
#
# The command gets no terminal, and its output comes line by line, the last line with a line end,
# so binary output belongs in a file. The script ends when everything the command started has closed its output. To stop a
# long command, stop the command itself and not this script.
set -u

file=${SECRETS_FILE:-$HOME/.config/my-secrets/tokens.env}

usage() {
  cat <<'USAGE'
Usage: with-secret.sh NAME... -- COMMAND [ARGUMENT]...
       with-secret.sh --check NAME...

  --check  only say whether each name has a value

SECRETS_FILE sets the file with the secrets; without it, ~/.config/my-secrets/tokens.env is used.
Exits with the status of the command, or with 125 when it did not get that far.
USAGE
}

# Never call this with anything that came out of the file.
refuse() { echo "with-secret: $1" >&2; exit 125; }

# Prints 1 and the value, or 0, for each name, each ended by a zero byte. The file is read in a
# shell of its own, without the caller's variables. Its errors go nowhere: they can quote the file,
# and the file can turn on tracing. A name the shell sets by itself, such as HOME, counts as missing.
values() {
  # shellcheck disable=SC2016 # text for another shell
  env -i HOME="$HOME" PATH="$PATH" bash --noprofile --norc -c '
    own=" "
    for name in "${@:2}"; do [ -z "${!name+set}" ] || own="$own$name "; done
    . "$1" > /dev/null < /dev/null
    { set +xv; } > /dev/null # The trace may be set to go where the values go.
    shift
    for name; do
      if [ -n "${!name:-}" ] && [[ $own != *" $name "* ]]; then printf "1%s\0" "${!name}"; else printf "0\0"; fi
    done' values "$file" "$@" 2> /dev/null
}

# Longest value first, so that a value inside a longer one does not leave the rest of it.
hide() {
  local by_line=()
  # mawk, the awk of Debian and Ubuntu, waits for 4096 bytes when it reads a pipe.
  case $(awk -W version 2>&1 < /dev/null) in mawk*) by_line=(-W interactive) ;; esac
  LC_ALL=C awk ${by_line[@]+"${by_line[@]}"} -v names="${names[*]}" '
    BEGIN {
      count = split(names, name, " ")
      for (i = 1; i <= count; i++) {
        lines = split(ENVIRON[name[i]], line, "\n")
        for (j = 1; j <= lines; j++) if (line[j] != "") value[++total] = line[j]
      }
      for (i = 2; i <= total; i++) {
        moved = value[i]
        for (j = i - 1; j >= 1 && length(value[j]) < length(moved); j--) value[j + 1] = value[j]
        value[j + 1] = moved
      }
    }
    {
      text = $0
      for (i = 1; i <= total; i++) {
        done = ""
        while ((at = index(text, value[i])) > 0) {
          done = done substr(text, 1, at - 1) "***"
          text = substr(text, at + length(value[i]))
        }
        text = done text
      }
      print text
      fflush()
    }'
}

check=no names=()
case ${1:-} in
  -h | --help) usage; exit 0 ;;
  --check) check=yes; shift ;;
esac
while [ $# -gt 0 ] && [ "$1" != -- ]; do
  [[ $1 =~ ^[A-Z_][A-Z0-9_]*$ ]] || { usage >&2; refuse "not a name in capitals, or -- is missing before the command"; }
  names+=("$1")
  shift
done
[ "${#names[@]}" -gt 0 ] || { usage >&2; refuse 'no name given'; }
if [ "$check" = yes ]; then
  [ $# = 0 ] || { usage >&2; refuse '--check takes no command'; }
else
  [ $# -ge 2 ] || { usage >&2; refuse 'no command given'; }
  shift
fi

case $file in */*) ;; *) file=./$file ;; esac
[ -r "$file" ] || refuse "cannot read the file with the secrets: $file"
mode=$(ls -ldL "$file")
[ "${mode:4:6}" = ------ ] || refuse "others can read the file with the secrets; the user should run: chmod 600 $file"

missing=() i=0
while IFS= read -r -d '' found; do
  name=${names[i]}
  i=$((i + 1))
  if [ "$found" = 0 ]; then
    missing+=("$name")
    [ "$check" = no ] || echo "$name: not set"
  elif [ "$check" = yes ]; then
    echo "$name: set"
  else
    export "$name=${found:1}"
  fi
done < <(values "${names[@]}")
unset found
[ "$i" = "${#names[@]}" ] || refuse "could not read the file with the secrets: $file"
if [ "${#missing[@]}" -gt 0 ]; then
  [ "$check" = no ] || exit 1
  refuse "not set: ${missing[*]}"
fi
[ "$check" = no ] || exit 0

# The two outputs stay apart: the inner pipe takes the errors, the outer one the rest.
{
  { "$@" 4>&-; } 2>&1 >&4 | hide >&2
  exit "${PIPESTATUS[0]}"
} 4>&1 | hide
exit "${PIPESTATUS[0]}"
