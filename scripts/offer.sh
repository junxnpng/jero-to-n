#!/usr/bin/env bash
# Offer a feature of this repository (B) to A: put a copy and a change note into upstream/.
# Usage: scripts/offer.sh [--dry-run] <kind>/<name> [--note FILE] [--repo DIR]
#        scripts/offer.sh [--dry-run] --clear <kind>/<name> [--repo DIR]
#        scripts/offer.sh --check [--repo DIR]
#   <kind>/<name>   copy the feature (the files git would commit) to upstream/<kind>/<name>/
#                   and write upstream/<kind>/<name>.md (from, date, source commit, base, tree).
#                   A new note's body says TODO; a second offer keeps the body; --note FILE
#                   replaces it. Stops on a secret (also in FILE) or an untracked file.
#   --clear F       A has taken F: remove upstream/F/ and upstream/F.md. upstream/BASES gets
#                   the offered tree, but only while it still holds the note's base.
#   --check         exit 1 while a note says TODO or a copy differs from its note or source.
#   --dry-run       show what would change; change nothing.
#   --repo DIR      the repository (default: the one holding this script).
# Nothing is committed. Exit codes: 0 done, 1 stop or --check failure, 2 usage.
# Needs bash 3.2 or later, git and python3 3.9 or later ($PYTHON names another interpreter).
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && env pwd -P)"
TOOLS="$REPO/tools"
export PYTHONDONTWRITEBYTECODE=1
usage() { sed -n '3,5p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//' >&2; exit 2; }
DRY=0 MODE=offer FEATURE="" NOTE="" TARGET="$REPO"
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --check) MODE=check ;;
    --clear) MODE=clear ;;
    --note|--repo)
      [ $# -ge 2 ] && [ -n "$2" ] || usage
      case "$1" in --note) NOTE="$2" ;; *) TARGET="$2" ;; esac
      shift ;;
    -h|--help) sed -n '2,/^set -euo/p' "${BASH_SOURCE[0]}" | sed '$d; s/^# \{0,1\}//'; exit 0 ;;
    -*) echo "offer: unknown option $1" >&2; usage ;;
    *) [ -z "$FEATURE" ] || usage; FEATURE="$1" ;;
  esac
  shift
done
case "$MODE" in
  check) if [ -n "$FEATURE$NOTE" ] || [ "$DRY" -eq 1 ]; then usage; fi ;;
  clear) if [ -z "$FEATURE" ] || [ -n "$NOTE" ]; then usage; fi ;;
  offer) [ -n "$FEATURE" ] || usage ;;
esac
[ -d "$TARGET" ] || { echo "offer: $TARGET is not a folder" >&2; exit 2; }
TARGET="$(cd "$TARGET" && env pwd -P)"
top="$(git -C "$TARGET" rev-parse --show-toplevel 2>/dev/null || true)"
if [ -z "$top" ] || [ "$(cd "$top" && env pwd -P)" != "$TARGET" ]; then
  echo "offer: $TARGET is not the top of a git work tree" >&2; exit 2
fi

PY="${PYTHON:-python3}"
command -v "$PY" >/dev/null 2>&1 || { echo "offer: $PY not found" >&2; exit 1; }
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' \
  || { echo "offer: $PY is older than Python 3.9" >&2; exit 1; }

args=("$MODE" --repo "$TARGET")
if [ "$DRY" -eq 1 ]; then args+=(--dry-run); fi
if [ -n "$NOTE" ]; then args+=(--note "$NOTE"); fi
if [ -n "$FEATURE" ]; then args+=("$FEATURE"); fi
exec "$PY" "$TOOLS/syncer.py" "${args[@]}"
