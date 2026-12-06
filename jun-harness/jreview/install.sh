#!/usr/bin/env bash
# Install chosen jreview skills where Claude Code reads skills, one folder link per skill.
#
# usage: install.sh [--dry-run | --apply | --check | --remove] [--skills-dir DIR] SKILL...
#        install.sh --list [--skills-dir DIR]
#
#   --dry-run   (default) show what --apply would do; change nothing
#   --apply     make DIR/SKILL a link to skills/SKILL in this folder, for each SKILL named
#   --check     change nothing; exit 0 when every SKILL named is linked here, 1 if not
#   --remove    remove the links of the SKILLs named (only links this script made)
#   --list      show the skills in skills/ and whether each is installed in DIR
#   --skills-dir DIR   skills folder to install into (default: ~/.claude/skills)
#
# At least one SKILL is required (except with --list). A link at DIR/SKILL whose target is
# inside skills/ of this folder is this script's own; anything else at that name stops the
# run before anything changes. The source of truth stays this folder: an edit here is live
# at once. Exit codes: 0 done, 1 refused or check failed, 2 usage error.
set -euo pipefail
# Byte-wise character ranges: [a-z] must not match upper case in any locale.
LC_ALL=C
export LC_ALL

usage() { sed -n '2,17p' "$0" | sed 's/^# \{0,1\}//' >&2; exit "${1:-2}"; }
refuse() { echo "install: refused: $*" >&2; exit 1; }

MODE=""
HOME_DIR="${HOME:-}"
SKILLS_DIR="${HOME_DIR:+$HOME_DIR/.claude/skills}"
NAMES=()
set_mode() {
  [ -z "$MODE" ] || { echo "install: only one of --dry-run, --apply, --check, --remove, --list" >&2; usage; }
  MODE="$1"
}
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) set_mode dry-run ;;
    --apply) set_mode apply ;;
    --check) set_mode check ;;
    --remove) set_mode remove ;;
    --list) set_mode list ;;
    --skills-dir) [ $# -ge 2 ] || usage; SKILLS_DIR="$2"; shift ;;
    -h | --help) usage 0 ;;
    -*) echo "install: unknown option: $1" >&2; usage ;;
    *) NAMES+=("$1") ;;
  esac
  shift
done
[ -n "$MODE" ] || MODE=dry-run
if [ "$MODE" = list ]; then
  [ "${#NAMES[@]}" -eq 0 ] || { echo "install: --list takes no skill names" >&2; usage; }
else
  [ "${#NAMES[@]}" -gt 0 ] || { echo "install: name at least one skill (see --list)" >&2; usage; }
fi

SRC="$(cd "$(dirname "$0")" && pwd -P)"
SKILLS_SRC="$SRC/skills"
[ -d "$SKILLS_SRC" ] || refuse "no skills folder here: $SKILLS_SRC"

[ -n "$SKILLS_DIR" ] || refuse "HOME is not set; name the skills folder with --skills-dir"
case "$SKILLS_DIR" in
  /*) ;;
  *) refuse "skills folder must be an absolute path: $SKILLS_DIR" ;;
esac
# A trailing slash would make the symlink test below look through the link.
while [ "$SKILLS_DIR" != / ] && [ "${SKILLS_DIR%/}" != "$SKILLS_DIR" ]; do
  SKILLS_DIR="${SKILLS_DIR%/}"
done
[ -d "$SKILLS_DIR" ] || refuse "skills folder does not exist: $SKILLS_DIR"
[ ! -L "$SKILLS_DIR" ] || refuse "skills folder is a symlink: $SKILLS_DIR"
SKILLS_DIR="$(cd "$SKILLS_DIR" && pwd -P)"
REAL_HOME=""
if [ -n "$HOME_DIR" ] && [ -d "$HOME_DIR" ]; then REAL_HOME="$(cd "$HOME_DIR" && pwd -P)"; fi
case "$SKILLS_DIR" in
  / | "$SKILLS_SRC" | "$SKILLS_SRC"/*) refuse "not a skills folder: $SKILLS_DIR" ;;
esac
if [ -n "$REAL_HOME" ] && [ "$SKILLS_DIR" = "$REAL_HOME" ]; then
  refuse "not a skills folder: $SKILLS_DIR"
fi

is_name() { # a skill name: lower-case letters, digits and '-', not starting with '-'
  case "$1" in
    "" | -* | *[!a-z0-9-]*) return 1 ;;
  esac
}

# State of DIR/<name>: absent, ok (links to skills/<name>), ours (links to another skill
# folder skills/<other>), or foreign (anything else: a folder, a file, a link elsewhere,
# a link through '..' or deeper than skills/<other>).
state() {
  local at="$SKILLS_DIR/$1" target rest real
  if [ ! -e "$at" ] && [ ! -L "$at" ]; then echo absent; return; fi
  if [ ! -L "$at" ]; then echo foreign; return; fi
  target="$(readlink "$at")"
  case "$target" in
    "$SKILLS_SRC"/*) rest="${target#"$SKILLS_SRC"/}" ;;
    *) echo foreign; return ;;
  esac
  # Exactly one path part that is a skill name: no '..', '.', '/' or empty part.
  if ! is_name "$rest"; then echo foreign; return; fi
  # When the target exists, it must resolve to that folder (not through another link).
  if [ -e "$target" ]; then
    real="$(cd "$target" 2> /dev/null && pwd -P)" || { echo foreign; return; }
    [ "$real" = "$SKILLS_SRC/$rest" ] || { echo foreign; return; }
  fi
  if [ "$rest" = "$1" ]; then echo ok; else echo ours; fi
}

if [ "$MODE" = list ]; then
  found=0
  for d in "$SKILLS_SRC"/*/; do
    [ -f "$d/SKILL.md" ] || continue
    name="$(basename "$d")"
    found=1
    case "$(state "$name")" in
      ok) echo "$name: installed" ;;
      absent) echo "$name: not installed" ;;
      ours) echo "$name: wrong link: $SKILLS_DIR/$name -> $(readlink "$SKILLS_DIR/$name")" ;;
      foreign) echo "$name: not installed; $SKILLS_DIR/$name is something else" ;;
    esac
  done
  [ "$found" = 1 ] || echo "no skills in $SKILLS_SRC"
  exit 0
fi

# Check every name before anything changes.
seen=" "
for name in "${NAMES[@]}"; do
  is_name "$name" || refuse "not a skill name: '$name' (lower-case letters, digits, '-')"
  case "$seen" in *" $name "*) refuse "skill named twice: $name" ;; esac
  seen="$seen$name "
  if [ "$MODE" != remove ] && [ ! -f "$SKILLS_SRC/$name/SKILL.md" ]; then
    refuse "unknown skill: $name (no $SKILLS_SRC/$name/SKILL.md; see --list)"
  fi
  if [ "$MODE" != check ] && [ "$(state "$name")" = foreign ]; then
    refuse "$SKILLS_DIR/$name exists and is not this script's link into $SKILLS_SRC; nothing changed"
  fi
done

case "$MODE" in
  check)
    bad=0
    for name in "${NAMES[@]}"; do
      at="$SKILLS_DIR/$name"
      case "$(state "$name")" in
        ok) echo "ok: $at -> $SKILLS_SRC/$name" ;;
        absent) echo "not installed: $at"; bad=1 ;;
        ours) echo "wrong link: $at -> $(readlink "$at")"; bad=1 ;;
        foreign) echo "not this script's: $at"; bad=1 ;;
      esac
    done
    exit "$bad"
    ;;
  dry-run | apply)
    for name in "${NAMES[@]}"; do
      at="$SKILLS_DIR/$name"
      case "$(state "$name")" in
        ok) echo "already linked: $at -> $SKILLS_SRC/$name" ;;
        absent) echo "link: $at -> $SKILLS_SRC/$name" ;;
        ours) echo "relink: $at -> $SKILLS_SRC/$name (was $(readlink "$at"))" ;;
      esac
    done
    if [ "$MODE" = dry-run ]; then
      echo "dry run: nothing changed (use --apply)"
      exit 0
    fi
    for name in "${NAMES[@]}"; do
      at="$SKILLS_DIR/$name"
      case "$(state "$name")" in
        ok) continue ;;
        ours) rm -- "$at" ;;
      esac
      ln -s "$SKILLS_SRC/$name" "$at"
      [ "$(state "$name")" = ok ] || refuse "link did not come out right: $at"
    done
    echo "installed: ${NAMES[*]} in $SKILLS_DIR"
    ;;
  remove)
    for name in "${NAMES[@]}"; do
      at="$SKILLS_DIR/$name"
      if [ "$(state "$name")" = absent ]; then
        echo "not installed: $at"
      else
        echo "remove link: $at -> $(readlink "$at")"
        rm -- "$at"
      fi
    done
    ;;
esac
