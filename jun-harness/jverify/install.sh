#!/usr/bin/env bash
# Install jverify skills where Claude Code reads skills, without copying them.
#
# usage: install.sh [--dry-run | --apply | --check | --remove] [--skills-dir DIR]
#                   [--only NAME]...
#
#   --dry-run   (default) show what --apply would do; change nothing
#   --apply     for each skill, create DIR/<skill>/ as a real folder holding one symlink
#               per entry of skills/<skill>/ (all but tests/ and dot files) plus a marker
#   --check     change nothing; exit 0 when every chosen skill is installed and matches
#               this source, 1 if not
#   --remove    remove what --apply created (the links, the marker, then the empty folder)
#   --skills-dir DIR   skills folder to install into (default: ~/.claude/skills)
#   --only NAME        act on this skill only; repeat for more (default: every skill)
#
# The source of truth stays this folder: an edit here is live at once. The script refuses
# rather than guesses: it never touches a DIR/<skill> it did not create, and it removes
# only its own links and marker.
set -euo pipefail

MARKER=.jverify-install

usage() { sed -n '2,19p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2; }
refuse() { echo "install: refused: $*" >&2; exit 1; }

MODE=dry-run
SKILLS_DIR="${HOME}/.claude/skills"
ONLY=()
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) MODE=dry-run ;;
    --apply) MODE=apply ;;
    --check) MODE=check ;;
    --remove) MODE=remove ;;
    --skills-dir) [ $# -ge 2 ] || usage; SKILLS_DIR="$2"; shift ;;
    --only) [ $# -ge 2 ] || usage; ONLY+=("$2"); shift ;;
    *) usage ;;
  esac
  shift
done

ROOT="$(cd "$(dirname "$0")" && pwd -P)"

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

ALL=()
while IFS= read -r -d '' d; do
  ALL+=("${d##*/}")
done < <(find "$ROOT/skills" -mindepth 1 -maxdepth 1 -type d -name 'jverify-*' -print0 | sort -z)
[ "${#ALL[@]}" -gt 0 ] || refuse "no skills under $ROOT/skills"
if [ "${#ONLY[@]}" -eq 0 ]; then
  SKILLS=("${ALL[@]}")
else
  for s in "${ONLY[@]}"; do
    case " ${ALL[*]} " in
      *" $s "*) ;;
      *) refuse "unknown skill: $s (known: ${ALL[*]})" ;;
    esac
  done
  SKILLS=("${ONLY[@]}")
fi

# Per skill: SRC (its source folder), TARGET, ENTRIES (what gets a link).
setup() {
  SRC="$ROOT/skills/$1"
  TARGET="$SKILLS_DIR/$1"
  [ -f "$SRC/SKILL.md" ] || refuse "no SKILL.md in $SRC"
  ENTRIES=()
  local e
  while IFS= read -r -d '' e; do
    e="${e##*/}"
    case "$e" in
      tests | .* | __pycache__) ;;
      *) ENTRIES+=("$e") ;;
    esac
  done < <(find "$SRC" -mindepth 1 -maxdepth 1 -print0 | sort -z)
}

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

# An installed item no longer in the source is a stale link of ours: list it apart.
stale_links() {
  local item
  while IFS= read -r -d '' item; do
    [ -L "$item" ] || continue
    case "$(readlink "$item")" in
      "$SRC"/*) [ -e "$item" ] || echo "${item##*/}" ;;
    esac
  done < <(find "$TARGET" -mindepth 1 -maxdepth 1 -print0)
}

FAILED=0
for skill in "${SKILLS[@]}"; do
  setup "$skill"
  STATE="$(state)"
  [ "$STATE" != foreign ] ||
    refuse "$TARGET exists and was not created by this script from $SRC; nothing changed"
  case "$MODE" in
    check)
      if [ "$STATE" = absent ]; then echo "not installed: $TARGET"; FAILED=1; continue; fi
      out="$(problems)"
      if [ -n "$out" ]; then echo "$out"; FAILED=1; continue; fi
      echo "ok: $TARGET -> $SRC"
      ;;
    dry-run | apply)
      STALE=()
      if [ "$STATE" = ours ]; then
        while IFS= read -r s; do [ -n "$s" ] && STALE+=("$s"); done < <(stale_links)
        out="$(problems | grep '^unknown item: ' || true)"
        for s in ${STALE[@]+"${STALE[@]}"}; do
          out="$(printf '%s\n' "$out" | grep -vxF "unknown item: $TARGET/$s" || true)"
        done
        [ -z "$out" ] || refuse "$TARGET holds items this script did not create:"$'\n'"$out"
      fi
      [ "$STATE" = ours ] || echo "create folder: $TARGET"
      for s in ${STALE[@]+"${STALE[@]}"}; do echo "remove stale link: $TARGET/$s"; done
      for e in "${ENTRIES[@]}"; do
        if [ "$STATE" = ours ] && [ -L "$TARGET/$e" ] &&
          [ "$(readlink "$TARGET/$e")" = "$SRC/$e" ]; then
          continue
        fi
        echo "link: $TARGET/$e -> $SRC/$e"
      done
      [ "$MODE" = apply ] || continue
      if [ "$STATE" = absent ]; then
        mkdir "$TARGET"
        printf '%s\n' "$SRC" > "$TARGET/$MARKER"
      fi
      for s in ${STALE[@]+"${STALE[@]}"}; do rm -- "${TARGET:?}/$s"; done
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
      if [ "$STATE" = absent ]; then echo "not installed: $TARGET"; continue; fi
      out="$(problems | grep '^unknown item: ' || true)"
      while IFS= read -r s; do
        [ -n "$s" ] || continue
        out="$(printf '%s\n' "$out" | grep -vxF "unknown item: $TARGET/$s" || true)"
      done < <(stale_links)
      [ -z "$out" ] || refuse "$TARGET holds items this script did not create:"$'\n'"$out"
      while IFS= read -r -d '' item; do
        [ -L "$item" ] || continue
        case "$(readlink "$item")" in
          "$SRC"/*) echo "remove link: $item"; rm -- "$item" ;;
        esac
      done < <(find "$TARGET" -mindepth 1 -maxdepth 1 -print0)
      if [ -e "$TARGET/.DS_Store" ]; then rm -- "$TARGET/.DS_Store"; fi
      rm -- "$TARGET/$MARKER"
      rmdir -- "$TARGET"
      echo "removed: $TARGET"
      ;;
  esac
done
[ "$MODE" != dry-run ] || echo "dry run: nothing changed (use --apply)"
exit "$FAILED"
