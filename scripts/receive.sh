#!/usr/bin/env bash
# Bring A's changed features from the vault folder C into this repository (B).
# Usage: scripts/receive.sh [--apply] [--from DIR] [--repo DIR]
#        scripts/receive.sh --apply --take <kind>/<name> [--from DIR] [--repo DIR]
#        scripts/receive.sh --apply --keep <kind>/<name> [--from DIR] [--repo DIR]
#   (no option)   dry run: list what would be added, changed, deleted or recorded.
#   --apply       write into the work tree and upstream/BASES; nothing is committed.
#   --take F      after a conflict: write C's version of F (every other check still applies;
#                 the other features of C are checked but not written).
#   --keep F      after a conflict: keep B's F and record C's version in BASES as seen.
#   --from DIR    the vault folder C (default $JERO_RELAY): outbox.list, CHANGES.md and the
#                 changed feature folders.
#   --repo DIR    the repository to write (default: the one holding this script).
# Stops before writing anything on: a list or file that does not match (vault not fully
# synced), an unsafe path, a symlink, a secret, an uncommitted change in a feature it would
# write or delete, a feature changed on both sides since the recorded base.
# Exit codes: 0 done or nothing to do, 1 stop (nothing changed), 2 usage.
# Needs bash 3.2 or later, git and python3 3.9 or later ($PYTHON names another interpreter).
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && env pwd -P)"
TOOLS="$REPO/tools"
export PYTHONDONTWRITEBYTECODE=1
usage() { sed -n '3,5p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//' >&2; exit 2; }
APPLY=0 FROM="${JERO_RELAY:-}" TARGET="$REPO" TAKE="" KEEP=""
while [ $# -gt 0 ]; do
  case "$1" in
    --apply) APPLY=1 ;;
    --from|--repo|--take|--keep)
      [ $# -ge 2 ] && [ -n "$2" ] || usage
      case "$1" in --from) FROM="$2" ;; --repo) TARGET="$2" ;; --take) TAKE="$2" ;; *) KEEP="$2" ;; esac
      shift ;;
    -h|--help) sed -n '2,/^set -euo/p' "${BASH_SOURCE[0]}" | sed '$d; s/^# \{0,1\}//'; exit 0 ;;
    *) echo "receive: unknown argument $1" >&2; usage ;;
  esac
  shift
done
if [ -z "$FROM" ]; then echo "receive: no vault folder: pass --from DIR or set JERO_RELAY" >&2; usage; fi
if [ -n "$TAKE" ] && [ -n "$KEEP" ]; then echo "receive: --take and --keep exclude each other" >&2; usage; fi
if [ -n "$TAKE$KEEP" ] && [ "$APPLY" -eq 0 ]; then echo "receive: --take and --keep go with --apply" >&2; usage; fi
[ -d "$TARGET" ] || { echo "receive: $TARGET is not a folder" >&2; exit 2; }
TARGET="$(cd "$TARGET" && env pwd -P)"
top="$(git -C "$TARGET" rev-parse --show-toplevel 2>/dev/null || true)"
if [ -z "$top" ] || [ "$(cd "$top" && env pwd -P)" != "$TARGET" ]; then
  echo "receive: $TARGET is not the top of a git work tree" >&2; exit 2
fi

PY="${PYTHON:-python3}"
command -v "$PY" >/dev/null 2>&1 || { echo "receive: $PY not found" >&2; exit 1; }
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' \
  || { echo "receive: $PY is older than Python 3.9" >&2; exit 1; }

args=(receive --repo "$TARGET" --from "$FROM")
if [ "$APPLY" -eq 1 ]; then args+=(--apply); fi
if [ -n "$TAKE" ]; then args+=(--take "$TAKE"); fi
if [ -n "$KEEP" ]; then args+=(--keep "$KEEP"); fi
exec "$PY" "$TOOLS/syncer.py" "${args[@]}"
