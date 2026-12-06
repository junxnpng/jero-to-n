#!/usr/bin/env bash
# Install the features named in a list: build dist/ from them, then link a Claude config
# folder to dist/.
# Usage: scripts/install.sh [--dry-run] [--apply] [--link [DIR]] [--prune] [--list FILE]
#                           [--dist DIR] [--machine-settings FILE] [--os mac|ubuntu]
#        scripts/install.sh --check [--link [DIR] | --no-link] [--list FILE] [--dist DIR]
#                           [--machine-settings FILE] [--os mac|ubuntu]
#   (neither --apply nor --link)  dry run of both, against the default DIR. Changes nothing.
#   --dry-run        with --apply, --link or --prune: show the plan only.
#   --apply          build dist/ from the list (in a sibling temp folder, then swapped in).
#   --link [DIR]     link DIR/<entry> -> dist/.claude/<entry>; agents/ and skills/ are real
#                    folders with one link per item. DIR: the next word unless it starts with
#                    -, else $CLAUDE_CONFIG_DIR, else ~/.claude. Alone, it needs a dist/ that
#                    matches the list.
#   --prune          remove links this script made (recorded in dist/LINKS) whose entry is no
#                    longer planned and that still point where they were made to point.
#                    Implies --link (default DIR).
#   --check          change nothing; exit 0 when dist/ and the links of DIR (default DIR when
#                    --link is not given) match the list; --no-link checks dist/ only.
#   --list FILE      the feature list (default ~/.config/jero-to-n/features.list); a
#                    settings.json changed by a tool is kept in <folder of FILE>/replaced/.
#   --dist DIR       the build folder (default <repo>/dist).
#   --machine-settings FILE
#                    a JSON file merged last, over the features' settings.json fragments
#                    (per-machine values such as model). No built-in path: without the option
#                    nothing is merged, and a FILE that does not exist merges nothing.
#   --os mac|ubuntu  the system name printed and passed on (detected: Darwin is mac, any
#                    Linux is ubuntu); the install itself behaves the same on both.
# Every run plans everything first and changes something only when nothing stops it.
# Exit codes: 0 done, nothing to do, or --check ok; 1 stop (nothing changed) or a --check
# difference; 2 usage.
# Needs bash 3.2 or later and python3 3.9 or later ($PYTHON names another interpreter).
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && env pwd -P)"
export PYTHONDONTWRITEBYTECODE=1  # a dry run writes nothing, not even tools/__pycache__
usage() {
  sed -n '3,6p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//' >&2
  exit 2
}
APPLY=0 LINK=0 DIR="" PRUNE=0 DRY=0 CHECK=0 NOLINK=0 LIST="" DIST="" MACHINE="" OS=""
while [ $# -gt 0 ]; do
  case "$1" in
    --apply) APPLY=1 ;;
    --link)
      LINK=1
      if [ $# -ge 2 ] && [ -n "$2" ] && [ "${2#-}" = "$2" ]; then DIR="$2"; shift; fi ;;
    --no-link) NOLINK=1 ;;
    --prune) PRUNE=1 ;;
    --dry-run) DRY=1 ;;
    --check) CHECK=1 ;;
    --list|--dist|--machine-settings|--os)
      [ $# -ge 2 ] && [ -n "$2" ] || usage
      case "$1" in
        --list) LIST="$2" ;; --dist) DIST="$2" ;; --machine-settings) MACHINE="$2" ;; *) OS="$2" ;;
      esac
      shift ;;
    -h|--help) sed -n '2,/^set -euo/p' "${BASH_SOURCE[0]}" | sed '$d; s/^# \{0,1\}//'; exit 0 ;;
    *) echo "install: unknown argument $1" >&2; usage ;;
  esac
  shift
done
if [ "$CHECK" -eq 1 ] && [ $((APPLY + PRUNE + DRY)) -gt 0 ]; then
  echo "install: --check does not go with --apply, --prune or --dry-run" >&2; usage
fi
if [ "$NOLINK" -eq 1 ] && { [ "$CHECK" -eq 0 ] || [ "$LINK" -eq 1 ]; }; then
  echo "install: --no-link goes with --check only, without --link" >&2; usage
fi
case "$OS" in
  mac|ubuntu) ;;
  "")
    case "$(uname -s)" in
      Darwin) OS=mac ;;
      Linux)
        OS=ubuntu
        if ! grep -qs '^ID=ubuntu' /etc/os-release; then echo "install: note: a Linux other than Ubuntu; treated as ubuntu"; fi ;;
      *) echo "install: unknown system $(uname -s); pass --os mac|ubuntu" >&2; exit 2 ;;
    esac ;;
  *) echo "install: --os must be mac or ubuntu" >&2; usage ;;
esac
export JERO_OS="$OS"

# Neither --apply nor --link: a dry run of both against the default DIR.
if [ "$CHECK" -eq 0 ] && [ "$APPLY" -eq 0 ] && [ "$LINK" -eq 0 ] && [ "$PRUNE" -eq 0 ]; then
  APPLY=1 LINK=1 DRY=1
fi
if [ "$PRUNE" -eq 1 ]; then LINK=1; fi
if [ "$CHECK" -eq 1 ] && [ "$NOLINK" -eq 0 ]; then LINK=1; fi
if [ "$LINK" -eq 1 ] && [ -z "$DIR" ]; then
  if [ -n "${CLAUDE_CONFIG_DIR:-}" ]; then DIR="$CLAUDE_CONFIG_DIR"; else DIR="${HOME:?HOME is not set}/.claude"; fi
fi
if [ -z "$LIST" ]; then LIST="${HOME:?HOME is not set}/.config/jero-to-n/features.list"; fi
if [ -z "$DIST" ]; then DIST="$REPO/dist"; fi

PY="${PYTHON:-python3}"
command -v "$PY" >/dev/null 2>&1 || { echo "install: $PY not found" >&2; exit 1; }
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' \
  || { echo "install: $PY is older than Python 3.9" >&2; exit 1; }

args=(--repo "$REPO" --list "$LIST" --dist "$DIST" --os "$OS")
if [ -n "$MACHINE" ]; then args+=(--machine-settings "$MACHINE"); fi
if [ "$LINK" -eq 1 ]; then args+=(--link "$DIR"); fi
if [ "$APPLY" -eq 1 ]; then args+=(--apply); fi
if [ "$PRUNE" -eq 1 ]; then args+=(--prune); fi
if [ "$DRY" -eq 1 ]; then args+=(--dry-run); fi
if [ "$CHECK" -eq 1 ]; then args+=(--check); fi
echo "install: system $OS"
exec "$PY" "$REPO/tools/installer.py" "${args[@]}"
