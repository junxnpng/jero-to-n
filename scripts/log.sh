#!/usr/bin/env bash
# Adds one line to the chief's log: a JSON object with the present time. For docs/history.md.
# Linux and macOS.
set -euo pipefail
export LC_ALL=C # Byte by byte, so that the check for control characters is the same everywhere.

file=${LOG_FILE:-$HOME/chief/history/log.jsonl}
steps=' asked agreed built reviewed fixed pr-open waiting chief note done dropped '

usage() {
  cat <<'USAGE'
Usage: log.sh [--branch REPOSITORY:BRANCH] JOB STEP SOURCE WHAT

  JOB     start date and a short name, such as 1228-login-bug; - for no job, only for the
          steps note and chief, and always for chief
  STEP    asked agreed built reviewed fixed pr-open waiting chief note done dropped
  SOURCE  tool, session id and machine, such as claude:1a2b3c4d@mac-mini
  WHAT    what happened, in UTF-8; - reads it from the standard input
  --branch is needed for the step pr-open

Adds the line to ~/chief/history/log.jsonl, or to the file in LOG_FILE. On a mistake it adds
nothing and exits with 1.
USAGE
}

refuse() { echo "log: $1" >&2; exit 1; }

# Prints a text as a JSON string.
quote() {
  local text=$1
  text=${text//\\/\\\\}
  text=${text//\"/\\\"}
  text=${text//$'\n'/\\n}
  text=${text//$'\r'/\\r}
  text=${text//$'\t'/\\t}
  printf '"%s"' "$text"
}

branch=
case ${1:-} in
  -h | --help) usage; exit 0 ;;
  --branch) [ $# -ge 2 ] || { usage >&2; exit 1; }; branch=$2; shift 2
    [[ $branch =~ ^[^[:space:]:]+:[^[:space:]:]+$ ]] || refuse "not a branch such as my-app:1228-login-bug: $branch" ;;
esac
[ $# = 4 ] || { usage >&2; exit 1; }
job=$1 step=$2 source=$3 what=$4
[ "$what" != - ] || what=$(cat)

[[ $job =~ ^(-|[0-9]{4}(-[a-z0-9]+)+)$ ]] || refuse "not a job name such as 1228-login-bug: $job"
[[ $step =~ ^[a-z-]+$ && $steps == *" $step "* ]] || refuse "not a step: $step"
case $step in
  chief) [ "$job" = - ] || refuse 'the step chief belongs to no job: use -' ;;
  note) ;;
  *) [ "$job" != - ] || refuse "the step $step needs a job" ;;
esac
[[ $source =~ ^[^[:space:]@]+:[^[:space:]@]+@[^[:space:]@]+$ ]] || refuse "not a source such as claude:1a2b3c4d@mac-mini: $source"
[ "$step" != pr-open ] || [ -n "$branch" ] || refuse 'the step pr-open needs --branch'
[[ $what == *[![:space:]]* ]] || refuse 'nothing to write'

line="{\"time\":\"$(date '+%Y-%m-%d %H:%M')\",\"job\":$(quote "$job"),\"step\":$(quote "$step")"
[ -z "$branch" ] || line+=",\"branch\":$(quote "$branch")"
line+=",\"what\":$(quote "$what"),\"source\":$(quote "$source")}"
[[ $line != *[$'\001'-$'\037'$'\177']* ]] || refuse 'the text holds a control character'

if command -v iconv > /dev/null; then
  printf '%s' "$line" | iconv -f UTF-8 -t UTF-8 > /dev/null 2>&1 || refuse 'the text is not valid UTF-8'
fi

[ ! -d "$file" ] || refuse "the log is a folder: $file"
umask 077
mkdir -p "$(dirname "$file")"
# One at a time: a long line is not written in one go, and another run could write into it.
lock=$file.lock tries=0
until mkdir "$lock" 2> /dev/null; do
  [ -d "$lock" ] || [ -w "$(dirname "$file")" ] || refuse "cannot write to the folder of the log: $(dirname "$file")"
  tries=$((tries + 1))
  [ "$tries" -lt 100 ] || refuse "another run holds the log; if there is none, remove the empty folder $lock"
  sleep 0.1
done
trap 'rmdir "$lock"' EXIT
# A line that was cut off must not take this one with it.
if [ -s "$file" ] && [ -n "$(tail -c 1 "$file")" ]; then line=$'\n'$line; fi
printf '%s\n' "$line" >> "$file"
