#!/usr/bin/env bash
# Link Claude Code / Codex config folders to this repo's dist/. Each part is independent.
# Usage: ./link.sh [--check [--entries-from BUILD]] [--allow-real-home] [--claude DIR] [--codex DIR]
#                  [--agents-skills PATH] [<home>]
#   --claude DIR          DIR/<entry> -> dist/.claude/<entry>, one link per top-level entry
#                         (DIR = the folder Claude Code reads: ~/.claude or $CLAUDE_CONFIG_DIR);
#                         skills/ is a real folder with one link per skill, because the tool
#                         keeps its own items there (Claude: skills/synced/)
#   --codex DIR           DIR/<entry> -> dist/.codex/<entry>   (~/.codex or $CODEX_HOME)
#   --agents-skills PATH  PATH -> dist/.agents/skills           (~/.agents/skills or <project>/.agents/skills)
#   <home>                shorthand for --claude <home>/.claude --codex <home>/.codex
#                         --agents-skills <home>/.agents/skills
# Per-entry links keep each tool's runtime state (sessions, history, caches) in DIR.
# Everything is planned first: if any link cannot be made (an existing file, a link that
# points elsewhere, or a file where a folder is needed), all problems are listed and nothing
# is changed. Nothing is overwritten.
# Stale links are reported, and removed when linking: only links this script would have made,
# i.e. DIR/<name> -> dist/<same folder>/<name> whose entry dist no longer has. Any other link
# (a hand-made alias, even one into this dist/) is never touched.
# --check   change nothing (not even a folder); list missing, wrong or stale links; exit 1 if any.
# --entries-from BUILD   with --check only: take the entry list from BUILD (a build made
#           elsewhere with tools/merge.py --out BUILD) while links still have to point into
#           dist/. This shows what linking would do after the next build without touching dist/.
# Refuses (exit 1): a DIR or PATH parent that is itself a symlink, and any target that resolves
# to a real home or into its .claude, .codex or .agents, unless --allow-real-home (cut-over
# only); --check skips that home refusal because it changes nothing. Real homes: $HOME, the passwd home, and the folders in $AI_TOOLS_PROTECT_HOMES
# (colon-separated; it can only add protection).
set -euo pipefail
# env pwd: the name on disk (bash's own pwd keeps the typed spelling on a case-insensitive
# file system, and every link holds this path).
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && env pwd -P)"
DIST="$REPO/dist"
CHECK=0 REAL_OK=0 CLAUDE="" CODEX="" AGENTS="" ENTRIES=""
usage() { echo "usage: $0 [--check [--entries-from BUILD]] [--allow-real-home] [--claude DIR] [--codex DIR] [--agents-skills PATH] [<home>]" >&2; exit 2; }
while [ $# -gt 0 ]; do
  case "$1" in
    --check) CHECK=1 ;;
    --allow-real-home) REAL_OK=1 ;;
    --claude|--codex|--agents-skills|--entries-from)
      [ $# -ge 2 ] && [ -n "$2" ] || usage
      case "$1" in
        --claude) CLAUDE="$2" ;; --codex) CODEX="$2" ;; --agents-skills) AGENTS="$2" ;;
        *) ENTRIES="$2" ;;
      esac
      shift ;;
    -*) echo "unknown option $1" >&2; usage ;;
    *)
      h="${1%/}"
      CLAUDE="${CLAUDE:-$h/.claude}" CODEX="${CODEX:-$h/.codex}" AGENTS="${AGENTS:-$h/.agents/skills}" ;;
  esac
  shift
done
[ -n "$CLAUDE$CODEX$AGENTS" ] || usage
SRC="$DIST"  # where the entry list is read; links always point into $DIST
if [ -n "$ENTRIES" ]; then
  [ "$CHECK" -eq 1 ] || { echo "link: --entries-from works with --check only" >&2; exit 2; }
  [ -d "$ENTRIES" ] || { echo "link: $ENTRIES is not a folder" >&2; exit 1; }
  SRC="$(cd "$ENTRIES" && pwd -P)"
fi
[ -f "$SRC/MANIFEST" ] || { echo "link: $SRC/MANIFEST missing; build first (./setup.sh, or tools/merge.py --out dist)" >&2; exit 1; }

abspath() { case "$1" in /*) printf '%s\n' "${1%/}" ;; *) printf '%s/%s\n' "$PWD" "${1%/}" ;; esac; }
physical() {  # the folder's name on disk: no symlinks, and the stored spelling on a
  # case-insensitive file system (bash's own pwd keeps the spelling that was typed)
  (cd "$1" && env pwd -P)
}
resolve() {  # physical path of $1, or of its deepest existing parent plus the rest
  local p="$1" rest=""
  while [ ! -d "$p" ]; do rest="/$(basename "$p")$rest"; p="$(dirname "$p")"; done
  printf '%s%s\n' "$(physical "$p")" "$rest"
}
# Portability (macOS: bash 3.2, BSD find, no getent): an empty array is expanded as
# ${a[@]+"${a[@]}"} (plain "${a[@]}" is an error under set -u before bash 4.4), and find
# is used without -printf.
passwd_home() {  # this user's home in the user database
  if command -v getent >/dev/null 2>&1; then
    getent passwd "$(id -un)" | cut -d: -f6 || true
  else
    python3 -c 'import os, pwd; print(pwd.getpwuid(os.getuid()).pw_dir)' 2>/dev/null || true
  fi
}
protected=()
IFS=: read -r -a extra <<< "${AI_TOOLS_PROTECT_HOMES:-}"
for h in "${HOME:-}" "$(passwd_home)" ${extra[@]+"${extra[@]}"}; do
  [ -n "$h" ] && [ -d "$h" ] || continue
  protected+=("$(physical "$h")")
done
refuse() { echo "link refused: $*" >&2; exit 1; }
guard() {  # $1 = the folder (or link path) we will write in/at
  local p r h
  p="$(abspath "$1")"
  if [ -L "$p" ] && [ "$p" != "$(abspath "$AGENTS")" ]; then refuse "$p is a symlink; give the real folder"; fi
  if [ -L "$(dirname "$p")" ]; then refuse "$(dirname "$p") is a symlink; give the real folder"; fi
  # An existing folder is compared under its physical name: on a case-insensitive file
  # system (macOS) ~/.CLAUDE is ~/.claude. A link path (--agents-skills) keeps its own name.
  if [ -d "$p" ] && [ ! -L "$p" ]; then r="$(resolve "$p")"
  else r="$(resolve "$(dirname "$p")")/$(basename "$p")"; fi
  # --check writes nothing, so it may inspect a real home (plan 1-2); linking still refuses.
  if [ "$REAL_OK" -eq 1 ] || [ "$CHECK" -eq 1 ]; then return 0; fi
  for h in ${protected[@]+"${protected[@]}"}; do
    case "$r/" in
      "$h/"|"$h/.claude/"*|"$h/.codex/"*|"$h/.agents/"*)
        refuse "$p is in the real home $h (pass --allow-real-home at cut-over only)" ;;
    esac
  done
}

LINKS=() DESTS=() FILLED=() FILLED_SUB=() BLOCKED=()
PER_ENTRY=(skills agents)  # dist subfolders linked one entry deeper (the tool, or older
                           # agent definitions linked from elsewhere, keep other items there)
add_dir() {  # $1 = folder to fill, $2 = dist subfolder
  local dir e
  dir="$(abspath "$1")"
  guard "$dir"
  if [ -e "$dir" ] && [ ! -d "$dir" ]; then BLOCKED+=("not a folder: $dir"); fi
  FILLED+=("$dir"); FILLED_SUB+=("$2")
  while IFS= read -r -d '' e; do
    e="${e##*/}"
    [ "$e" != .DS_Store ] || continue  # Finder metadata, never an entry
    if [ -d "$SRC/$2/$e" ] && [ ! -L "$SRC/$2/$e" ] && [[ " ${PER_ENTRY[*]} " == *" $e "* ]]; then
      add_dir "$dir/$e" "$2/$e"
      continue
    fi
    LINKS+=("$dir/$e"); DESTS+=("$DIST/$2/$e")
  done < <(find "$SRC/$2" -mindepth 1 -maxdepth 1 -print0 | sort -z)
}
if [ -n "$CLAUDE" ]; then
  [ -d "$SRC/.claude" ] || refuse "$SRC/.claude missing (nothing generated for Claude yet)"
  add_dir "$CLAUDE" .claude
fi
if [ -n "$CODEX" ]; then
  [ -d "$SRC/.codex" ] || refuse "$SRC/.codex missing"
  add_dir "$CODEX" .codex
fi
if [ -n "$AGENTS" ]; then
  [ -d "$SRC/.agents/skills" ] || refuse "$SRC/.agents/skills missing (no skill has the codex target)"
  guard "$AGENTS"
  LINKS+=("$(abspath "$AGENTS")"); DESTS+=("$DIST/.agents/skills")
fi

# Stale: links in the filled folders that mirror their own name in this dist/ folder
# (DIR/<name> -> dist/<sub>/<name>, the shape add_dir makes) but are not planned.
STALE=()
for k in "${!FILLED[@]}"; do
  dir="${FILLED[$k]}"
  [ -d "$dir" ] && [ ! -L "$dir" ] || continue
  while IFS= read -r -d '' l; do
    t="$(readlink "$l")"
    [ "$t" = "$DIST/${FILLED_SUB[$k]}/$(basename "$l")" ] || continue
    planned=0
    for x in ${LINKS[@]+"${LINKS[@]}"}; do [ "$x" = "$l" ] && planned=1 && break; done
    [ "$planned" -eq 1 ] || STALE+=("$l")
  done < <(find "$dir" -mindepth 1 -maxdepth 1 -type l -print0)
done

todo=() problems=(${BLOCKED[@]+"${BLOCKED[@]}"})
for i in "${!LINKS[@]}"; do
  l="${LINKS[$i]}" d="${DESTS[$i]}"
  if [ -L "$l" ] && [ "$(readlink "$l")" = "$d" ]; then continue; fi
  if [ -L "$l" ]; then problems+=("wrong: $l -> $(readlink "$l") (want $d)")
  elif [ -e "$l" ]; then problems+=("not a link: $l")
  else todo+=("$i"); continue; fi
done

if [ "$CHECK" -eq 1 ]; then
  for i in ${todo[@]+"${todo[@]}"}; do echo "missing: ${LINKS[$i]}"; done
  for p in ${problems[@]+"${problems[@]}"}; do echo "$p"; done
  for s in ${STALE[@]+"${STALE[@]}"}; do echo "stale: $s -> $(readlink "$s")"; done
  n=$(( ${#todo[@]} + ${#problems[@]} + ${#STALE[@]} ))
  if [ "$n" -eq 0 ]; then echo "link --check: ok (${#LINKS[@]} link(s))"; exit 0; fi
  exit 1
fi
if [ "${#problems[@]}" -gt 0 ]; then
  for p in ${problems[@]+"${problems[@]}"}; do echo "link refused: $p (move it away first)" >&2; done
  echo "link: nothing changed" >&2
  exit 1
fi
for s in ${STALE[@]+"${STALE[@]}"}; do rm -- "$s"; echo "removed stale: $s"; done
for i in ${todo[@]+"${todo[@]}"}; do
  mkdir -p "$(dirname "${LINKS[$i]}")"
  ln -s "${DESTS[$i]}" "${LINKS[$i]}"
  echo "linked: ${LINKS[$i]} -> ${DESTS[$i]}"
done
echo "link: ok (${#LINKS[@]} link(s), ${#todo[@]} new)"
