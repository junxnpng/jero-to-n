#!/usr/bin/env bash
# Install the jreview skill where Claude Code reads skills, without copying it.
#
# usage: install.sh [--dry-run | --apply | --check | --remove] [--skills-dir DIR]
#
#   --dry-run   (default) show what --apply would do; change nothing
#   --apply     create DIR/jreview/ as a real folder holding one symlink per skill entry
#               (SKILL.md, settings.yaml, roles, references, templates, bin) plus a marker file
#   --check     change nothing; exit 0 when the installed skill matches this source, 1 if not
#   --remove    remove what --apply created (the links, the marker, then the empty folder)
#   --skills-dir DIR   skills folder to install into (default: ~/.claude/skills)
#
# The source of truth stays this folder: the installed skill is links into it, so an edit
# here is live at once. spec.md, plan.md, the review files, README.md and tests/ are not
# linked. The script refuses rather than guesses: it never touches a DIR/jreview it did not
# create, and it removes only its own links and marker.
set -euo pipefail

ENTRIES=(SKILL.md settings.yaml roles references templates bin)
NAME=jreview
MARKER=.jreview-install

usage() { sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2; }
refuse() { echo "install: refused: $*" >&2; exit 1; }

MODE=dry-run
SKILLS_DIR="${HOME}/.claude/skills"
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) MODE=dry-run ;;
    --apply) MODE=apply ;;
    --check) MODE=check ;;
    --remove) MODE=remove ;;
    --skills-dir) [ $# -ge 2 ] || usage; SKILLS_DIR="$2"; shift ;;
    *) usage ;;
  esac
  shift
done

SRC="$(cd "$(dirname "$0")" && pwd -P)"
for e in "${ENTRIES[@]}"; do
  [ -e "$SRC/$e" ] || refuse "source entry missing: $SRC/$e"
done

case "$SKILLS_DIR" in
  /*) ;;
  *) refuse "skills folder must be an absolute path: $SKILLS_DIR" ;;
esac
[ -d "$SKILLS_DIR" ] || refuse "skills folder does not exist: $SKILLS_DIR"
[ ! -L "$SKILLS_DIR" ] || refuse "skills folder is a symlink: $SKILLS_DIR"
SKILLS_DIR="$(cd "$SKILLS_DIR" && pwd -P)"
case "$SKILLS_DIR" in
  / | "$HOME") refuse "not a skills folder: $SKILLS_DIR" ;;
esac
TARGET="$SKILLS_DIR/$NAME"

# State of the target: absent, ours (marker names this source), or foreign.
state() {
  if [ ! -e "$TARGET" ] && [ ! -L "$TARGET" ]; then echo absent; return; fi
  if [ -L "$TARGET" ] || [ ! -d "$TARGET" ]; then echo foreign; return; fi
  if [ -f "$TARGET/$MARKER" ] && [ ! -L "$TARGET/$MARKER" ] &&
    [ "$(cat "$TARGET/$MARKER")" = "$SRC" ]; then
    echo ours
  else
    echo foreign
  fi
}

# Problems of an installed skill, one per line; nothing when it matches the source.
problems() {
  local e item
  for e in "${ENTRIES[@]}"; do
    if [ ! -L "$TARGET/$e" ]; then
      echo "missing link: $TARGET/$e"
    elif [ "$(readlink "$TARGET/$e")" != "$SRC/$e" ]; then
      echo "wrong link: $TARGET/$e -> $(readlink "$TARGET/$e")"
    fi
  done
  while IFS= read -r -d '' item; do
    item="${item##*/}"
    [ "$item" = "$MARKER" ] && continue
    [ "$item" = .DS_Store ] && continue
    case " ${ENTRIES[*]} " in
      *" $item "*) ;;
      *) echo "unknown item: $TARGET/$item" ;;
    esac
  done < <(find "$TARGET" -mindepth 1 -maxdepth 1 -print0)
}

STATE="$(state)"
[ "$STATE" != foreign ] ||
  refuse "$TARGET exists and was not created by this script from $SRC; nothing changed"

case "$MODE" in
  check)
    if [ "$STATE" = absent ]; then echo "not installed: $TARGET"; exit 1; fi
    out="$(problems)"
    if [ -n "$out" ]; then echo "$out"; exit 1; fi
    echo "ok: $TARGET -> $SRC"
    ;;
  dry-run | apply)
    if [ "$STATE" = ours ]; then
      out="$(problems)"
      if echo "$out" | grep -q '^unknown item: '; then
        refuse "$TARGET holds items this script did not create:"$'\n'"$out"
      fi
    fi
    [ "$STATE" = ours ] || echo "create folder: $TARGET"
    for e in "${ENTRIES[@]}"; do
      if [ "$STATE" = ours ] && [ -L "$TARGET/$e" ] &&
        [ "$(readlink "$TARGET/$e")" = "$SRC/$e" ]; then
        continue
      fi
      echo "link: $TARGET/$e -> $SRC/$e"
    done
    if [ "$MODE" = dry-run ]; then
      echo "dry run: nothing changed (use --apply)"
      exit 0
    fi
    if [ "$STATE" = absent ]; then
      mkdir "$TARGET"
      printf '%s\n' "$SRC" > "$TARGET/$MARKER"
    fi
    for e in "${ENTRIES[@]}"; do
      if [ -L "$TARGET/$e" ]; then
        [ "$(readlink "$TARGET/$e")" = "$SRC/$e" ] && continue
        rm -- "$TARGET/$e"
      elif [ -e "$TARGET/$e" ]; then
        refuse "$TARGET/$e exists and is not a link"
      fi
      ln -s "$SRC/$e" "$TARGET/$e"
    done
    out="$(problems)"
    [ -z "$out" ] || { echo "$out" >&2; exit 1; }
    echo "installed: $TARGET -> $SRC"
    ;;
  remove)
    if [ "$STATE" = absent ]; then echo "not installed: $TARGET"; exit 0; fi
    out="$(problems)"
    if echo "$out" | grep -q '^unknown item: '; then
      refuse "$TARGET holds items this script did not create:"$'\n'"$out"
    fi
    for e in "${ENTRIES[@]}"; do
      if [ -L "$TARGET/$e" ]; then
        echo "remove link: $TARGET/$e"
        rm -- "$TARGET/$e"
      fi
    done
    if [ -e "$TARGET/.DS_Store" ]; then rm -- "$TARGET/.DS_Store"; fi
    rm -- "$TARGET/$MARKER"
    rmdir -- "$TARGET"
    echo "removed: $TARGET"
    ;;
esac
