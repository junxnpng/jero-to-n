#!/usr/bin/env bash
# Build the personal Claude Code settings of this repo into dist/ and link the Claude config
# folder to it.
# Usage: ./setup.sh [--check] [--claude DIR]
#        ./setup.sh --apply [--backup-existing] [--reset-dist] [--claude DIR]
#   (no option)        dry run: show what a build would change in dist/ and which links would
#                      be made or removed. Changes nothing (the build is made in a temp folder).
#   --check            the same report; exit 1 when anything is pending. Use it after --apply.
#   --apply            build dist/ (tools/merge.py), then link DIR/<entry> -> dist/.claude/<entry>
#                      (link.sh: one link per entry; nothing is overwritten).
#   --backup-existing  with --apply: a file, folder or foreign link that is in the way of a link
#                      is moved to DIR/link-backups/<time>/ first. Without this option
#                      such an entry stops the run before anything is changed.
#   --reset-dist       with --apply: a dist/ that was changed after its build (a hand edit, or a
#                      tool that saved settings through the settings.json link) is moved to
#                      dist.replaced-<time>/ and built anew. Without this option it stops the run.
#   --claude DIR       the folder Claude Code reads (default: $CLAUDE_CONFIG_DIR, else ~/.claude).
# Everything is planned first; --apply changes something only when the whole plan can be done.
# Undo: remove the links the run printed ("linked: ...") and move the entries of the backup
# folder back. Runtime state (sessions, history, caches) stays in DIR and is never touched.
# Needs bash 3.2 or later and python3 3.9 or later ($PYTHON names another interpreter).
# Works on Linux and macOS.
set -euo pipefail

# env pwd: the name on disk (bash's own pwd keeps the typed spelling on a case-insensitive
# file system, and every link holds this path).
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && env pwd -P)"
export PYTHONDONTWRITEBYTECODE=1  # a dry run writes nothing, not even tools/__pycache__
APPLY=0 CHECK=0 BACKUP=0 RESET=0 CLAUDE="${CLAUDE_CONFIG_DIR:-}"
usage() {
  echo "usage: $0 [--check] [--claude DIR]" >&2
  echo "       $0 --apply [--backup-existing] [--reset-dist] [--claude DIR]" >&2
  exit 2
}
while [ $# -gt 0 ]; do
  case "$1" in
    --apply) APPLY=1 ;;
    --check) CHECK=1 ;;
    --backup-existing) BACKUP=1 ;;
    --reset-dist) RESET=1 ;;
    --claude) [ $# -ge 2 ] && [ -n "$2" ] || usage; CLAUDE="$2"; shift ;;
    -h|--help) sed -n '2,/^set -euo/p' "${BASH_SOURCE[0]}" | sed '$d; s/^# \{0,1\}//'; exit 0 ;;
    *) echo "setup: unknown argument $1" >&2; usage ;;
  esac
  shift
done
if [ "$APPLY" -eq 1 ] && [ "$CHECK" -eq 1 ]; then echo "setup: --apply and --check exclude each other" >&2; usage; fi
if [ "$APPLY" -eq 0 ] && [ $((BACKUP + RESET)) -gt 0 ]; then
  echo "setup: --backup-existing and --reset-dist need --apply" >&2; usage
fi
if [ -z "$CLAUDE" ]; then CLAUDE="${HOME:?HOME is not set}/.claude"; fi
case "$CLAUDE" in /*) ;; *) CLAUDE="$PWD/$CLAUDE" ;; esac
CLAUDE="${CLAUDE%/}"
[ -n "$CLAUDE" ] || { echo "setup: the config folder cannot be /" >&2; exit 1; }

PY="${PYTHON:-python3}"
command -v "$PY" >/dev/null 2>&1 || { echo "setup: $PY not found" >&2; exit 1; }
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' \
  || { echo "setup: $PY is older than Python 3.9" >&2; exit 1; }

DIST="$REPO/dist"
STAMP="$(date +%Y%m%d-%H%M%S)"
TMP="$(mktemp -d)"  # on its own line: a failure stops the script here
if [ -z "$TMP" ] || [ ! -d "$TMP" ]; then echo "setup: mktemp gave no folder" >&2; exit 1; fi
TMP="$(cd "$TMP" && env pwd -P)"
trap 'rm -rf -- "$TMP"' EXIT
indent() { sed 's/^/  /'; }

# --- 1. plan: build in a temp folder, compare with dist/, ask link.sh what it would do ---------
if ! "$PY" "$REPO/tools/merge.py" --repo "$REPO" --out "$TMP/dist" > "$TMP/merge.log" 2>&1; then
  echo "setup: the build failed; nothing changed" >&2
  indent < "$TMP/merge.log" >&2
  exit 1
fi
entries="$(grep -c -v '^#' "$TMP/dist/MANIFEST" || true)"

dist_state=none  # none | clean | edited
if [ -e "$DIST" ] || [ -L "$DIST" ]; then
  if "$PY" "$REPO/tools/distctl.py" verify "$DIST" > "$TMP/verify.log" 2>&1; then dist_state=clean
  else dist_state=edited; fi
fi
build_diff=""
if [ "$dist_state" != none ] && [ -d "$DIST" ] && [ ! -L "$DIST" ]; then
  build_diff="$("$PY" "$REPO/tools/distctl.py" diff "$DIST" "$TMP/dist")"
fi

set +e
link_out="$(bash "$REPO/link.sh" --check --entries-from "$TMP/dist" --claude "$CLAUDE" 2>&1)"
link_rc=$?
set -e
conflicts=() link_todo=0 link_error=0
while IFS= read -r line; do
  case "$line" in
    "missing: "*|"stale: "*) link_todo=$((link_todo + 1)) ;;
    "not a link: "*) conflicts+=("${line#not a link: }") ;;
    "not a folder: "*) conflicts+=("${line#not a folder: }") ;;
    "wrong: "*)
      # "wrong: <link> -> <its target> (want <dest>)": a name may hold " -> " itself, so
      # take the split that names a link whose target gives back exactly this line.
      rest="${line#wrong: }" p="" found=""
      while case "$rest" in *" -> "*) true ;; *) false ;; esac; do
        p="$p${rest%%" -> "*}"
        rest="${rest#*" -> "}"
        if [ -L "$p" ]; then
          case "$line" in "wrong: $p -> $(readlink "$p") (want "*) found="$p"; break ;; esac
        fi
        p="$p -> "
      done
      if [ -n "$found" ]; then conflicts+=("$found"); else link_error=1; fi ;;
    "link --check: ok"*|"") ;;
    *) link_error=1 ;;
  esac
done <<EOF
$link_out
EOF
if [ "$link_error" -eq 1 ] || [ "$link_rc" -gt 1 ]; then
  echo "setup: link.sh cannot plan the links for $CLAUDE; nothing changed" >&2
  printf '%s\n' "$link_out" | indent >&2
  exit 1
fi

# --- 2. report -------------------------------------------------------------------------------
pending=0
echo "setup: config folder $CLAUDE"
case "$dist_state" in
  none) pending=1; echo "setup: $DIST is not built yet ($entries entries to write)" ;;
  edited)
    pending=1
    echo "setup: $DIST was changed after its build:"
    grep -v 'was changed outside' "$TMP/verify.log" | indent || true ;;
  clean)
    if [ -n "$build_diff" ]; then
      pending=1
      echo "setup: a build changes $DIST:"
      printf '%s\n' "$build_diff" | indent
    else echo "setup: $DIST is up to date ($entries entries)"; fi ;;
esac
if [ "$link_rc" -eq 0 ]; then echo "setup: links are in place"
else
  pending=1
  echo "setup: links to make, entries in the way (wrong, not a link, not a folder), links to remove (stale):"
  printf '%s\n' "$link_out" | indent
fi

if [ "$APPLY" -eq 0 ]; then
  if [ "$pending" -eq 0 ]; then echo "setup: nothing to do"; exit 0; fi
  hint="./setup.sh --apply"
  if [ "${#conflicts[@]}" -gt 0 ]; then hint="$hint --backup-existing"; fi
  if [ "$dist_state" = edited ]; then hint="$hint --reset-dist"; fi
  echo "setup: dry run, nothing changed. To do it: $hint"
  [ "$CHECK" -eq 0 ] || exit 1
  exit 0
fi

# --- 3. apply --------------------------------------------------------------------------------
if [ "$pending" -eq 0 ]; then echo "setup: nothing to do"; exit 0; fi
if [ "$dist_state" = edited ] && [ "$RESET" -eq 0 ]; then
  echo "setup: refused, nothing changed: $DIST was changed after its build (listed above)." >&2
  echo "  Move a change you want to keep into its source (jun-harness/, jun-skills/), then run" >&2
  echo "  with --reset-dist: the changed dist/ is kept as dist.replaced-<time>/." >&2
  exit 1
fi
if [ "${#conflicts[@]}" -gt 0 ] && [ "$BACKUP" -eq 0 ]; then
  echo "setup: refused, nothing changed: ${#conflicts[@]} existing entr(y/ies) in the way (listed above)." >&2
  echo "  Move them away, or run with --backup-existing to move them to" >&2
  echo "  $CLAUDE/link-backups/<time>/." >&2
  exit 1
fi
BACKUP_DIR="$CLAUDE/link-backups/$STAMP"
REPLACED="$REPO/dist.replaced-$STAMP"
if [ "${#conflicts[@]}" -gt 0 ]; then
  if [ -e "$BACKUP_DIR" ] || [ -L "$BACKUP_DIR" ]; then
    echo "setup: refused, nothing changed: $BACKUP_DIR exists" >&2; exit 1
  fi
  for p in "${conflicts[@]}"; do  # only entries inside the config folder are ever moved
    case "$p" in
      *"/../"*|*"/..") echo "setup: refused, nothing changed: odd path $p" >&2; exit 1 ;;
      "$CLAUDE"/*) ;;
      *) echo "setup: refused, nothing changed: $p is outside $CLAUDE" >&2; exit 1 ;;
    esac
    if [ ! -e "$p" ] && [ ! -L "$p" ]; then
      echo "setup: refused, nothing changed: $p does not exist" >&2; exit 1
    fi
  done
fi
if [ "$dist_state" = edited ]; then
  if [ -e "$REPLACED" ] || [ -L "$REPLACED" ]; then
    echo "setup: refused, nothing changed: $REPLACED exists" >&2; exit 1
  fi
  mv -- "$DIST" "$REPLACED"
  echo "setup: moved the changed dist/ to $REPLACED"
fi
"$PY" "$REPO/tools/merge.py" --repo "$REPO" --out "$DIST"
moved=()
if [ "${#conflicts[@]}" -gt 0 ]; then
  for p in "${conflicts[@]}"; do
    rel="${p#"$CLAUDE"/}"
    mkdir -p "$BACKUP_DIR/$(dirname "$rel")"
    mv -- "$p" "$BACKUP_DIR/$rel"
    moved+=("$rel")
    echo "setup: moved $p -> $BACKUP_DIR/$rel"
  done
fi
if ! bash "$REPO/link.sh" --allow-real-home --claude "$CLAUDE"; then
  echo "setup: linking failed after the build; links printed above as \"linked:\" were made" >&2
  for rel in ${moved[@]+"${moved[@]}"}; do  # put back what was moved, where its place is still free
    if [ ! -e "$CLAUDE/$rel" ] && [ ! -L "$CLAUDE/$rel" ]; then
      mv -- "$BACKUP_DIR/$rel" "$CLAUDE/$rel"
      echo "setup: moved back $CLAUDE/$rel" >&2
    else
      echo "setup: $CLAUDE/$rel is taken now; its old entry stays in $BACKUP_DIR/$rel" >&2
    fi
  done
  exit 1
fi
bash "$REPO/link.sh" --check --claude "$CLAUDE"
command -v jq >/dev/null 2>&1 || echo "setup: note: jq is not installed; the status line needs it"
echo "setup: done. Start a new Claude Code session to load the settings."
