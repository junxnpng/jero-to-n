#!/usr/bin/env bash
# Bring the personal settings from the vault relay folder into this repo's work tree.
# Usage: ./sync-from-vault.sh [--apply] [--relay DIR]
#        ./sync-from-vault.sh --scripts-diff | --scripts-seen [--relay DIR]
#   (no option)     dry run: list what would be added, changed or deleted here. Changes nothing.
#   --apply         mirror the relay into the work tree. Nothing is committed.
#   --scripts-diff  show how the relay's build scripts differ from this repo's. Changes nothing.
#   --scripts-seen  record the relay's build scripts as reviewed (writes .relay-scripts.sha256).
#   --relay DIR     the relay folder: it holds jun-harness/, jun-skills/ and jun-scripts/
#                   (default: $JERO_RELAY; there is no built-in path).
# Mirrored:     jun-harness/, jun-skills/ (deletions included) and skills.list (jun-scripts/).
# Not mirrored: link.sh and tools/. This repo keeps its own versions (they also run on macOS).
#               When the relay's versions change, every run says so until --scripts-seen.
# Checked before anything is written:
#   - the relay holds all three sources (a half-synced vault never deletes files here);
#   - no relay file holds a secret (the shapes of this repo's
#     jun-harness/claude/hooks/secret_guard.py); this repo is public;
#   - with --apply: the mirrored paths have no uncommitted change, so one command undoes a
#     sync:  git restore --staged --worktree jun-harness jun-skills skills.list && git clean -fd jun-harness jun-skills
# After --apply, files that start with #! are made executable (the relay drops that bit).
# Next: ./setup.sh (dry run), review `git diff`, commit, ./setup.sh --apply.
# Needs bash 3.2 or later, python3, rsync and git. Works on Linux and macOS.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
MODE=dry RELAY="${JERO_RELAY:-}"
usage() {
  echo "usage: $0 [--apply | --scripts-diff | --scripts-seen] [--relay DIR]" >&2
  exit 2
}
while [ $# -gt 0 ]; do
  case "$1" in
    --apply) MODE=apply ;;
    --scripts-diff) MODE=scripts-diff ;;
    --scripts-seen) MODE=scripts-seen ;;
    --relay) [ $# -ge 2 ] && [ -n "$2" ] || usage; RELAY="$2"; shift ;;
    -h|--help) sed -n '2,/^set -euo/p' "${BASH_SOURCE[0]}" | sed '$d; s/^# \{0,1\}//'; exit 0 ;;
    *) echo "sync: unknown argument $1" >&2; usage ;;
  esac
  shift
done
[ -n "$RELAY" ] || { echo "sync: no relay folder: pass --relay DIR or set JERO_RELAY" >&2; usage; }
[ -d "$RELAY" ] || { echo "sync: $RELAY is not a folder" >&2; exit 1; }
RELAY="$(cd "$RELAY" && pwd -P)"
PY="${PYTHON:-python3}"
DIRS=(jun-harness jun-skills)
SEEN_FILE="$REPO/.relay-scripts.sha256"

# --- the relay must be whole ---------------------------------------------------------------
for d in "${DIRS[@]}" jun-scripts; do
  if [ ! -d "$RELAY/$d" ] || [ -L "$RELAY/$d" ]; then
    echo "sync: refused: $RELAY/$d is missing or not a real folder" >&2; exit 1
  fi
done
for f in jun-harness/AGENTS.md jun-harness/claude/settings.json jun-scripts/skills.list \
  jun-scripts/link.sh jun-scripts/tools/merge.py; do
  [ -f "$RELAY/$f" ] || { echo "sync: refused: $RELAY/$f is missing (relay not fully synced?)" >&2; exit 1; }
done
if [ -z "$(find "$RELAY/jun-skills" -name SKILL.md -print | head -n 1)" ]; then
  echo "sync: refused: no SKILL.md under $RELAY/jun-skills (relay not fully synced?)" >&2; exit 1
fi

scripts_hash() {  # one hash over the relay's build scripts (names and contents)
  "$PY" - "$RELAY/jun-scripts" <<'PYEOF'
import hashlib, os, sys
root = sys.argv[1]
h = hashlib.sha256()
for dp, dns, fns in os.walk(root):
    dns[:] = sorted(d for d in dns if d != "__pycache__")
    for n in sorted(fns):
        if n in (".DS_Store", "skills.list") or n.endswith(".pyc"):
            continue
        p = os.path.join(dp, n)
        h.update(os.path.relpath(p, root).encode() + b"\0")
        with open(p, "rb") as f:
            h.update(f.read())
        h.update(b"\0")
print(h.hexdigest())
PYEOF
}

if [ "$MODE" = scripts-diff ]; then
  rc=0
  diff -u "$REPO/link.sh" "$RELAY/jun-scripts/link.sh" || rc=1
  diff -ru -x __pycache__ -x .DS_Store "$REPO/tools" "$RELAY/jun-scripts/tools" || rc=1
  if [ "$rc" -eq 0 ]; then echo "sync: the relay's build scripts equal this repo's"
  else echo "sync: (- this repo, + relay). Port what is needed by hand, then run --scripts-seen."; fi
  exit 0
fi
if [ "$MODE" = scripts-seen ]; then
  scripts_hash > "$SEEN_FILE"
  echo "sync: recorded the relay's build scripts as reviewed in $SEEN_FILE"
  exit 0
fi

# --- no secret may reach this (public) repo ------------------------------------------------
GUARD_DIR="$REPO/jun-harness/claude/hooks"
[ -f "$GUARD_DIR/secret_guard.py" ] || { echo "sync: refused: $GUARD_DIR/secret_guard.py is missing; cannot check for secrets" >&2; exit 1; }
if ! "$PY" - "$GUARD_DIR" "$RELAY/jun-harness" "$RELAY/jun-skills" "$RELAY/jun-scripts/skills.list" <<'PYEOF'
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import secret_guard

def files(root):
    if os.path.isfile(root):
        yield root
        return
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d != "__pycache__"]
        for n in fns:
            if n != ".DS_Store" and not n.endswith(".pyc"):
                yield os.path.join(dp, n)

bad = 0
for root in sys.argv[2:]:
    for p in files(root):
        if os.path.islink(p):
            continue
        with open(p, encoding="utf-8", errors="ignore") as f:
            hits = secret_guard.findings(f.read(), os.environ)
        if hits:  # the kind only: the matched text is never printed
            bad += 1
            print(f"sync: secret in {p}: {', '.join(hits)}", file=sys.stderr)
sys.exit(1 if bad else 0)
PYEOF
then
  echo "sync: refused: nothing changed" >&2; exit 1
fi

# --- plan ----------------------------------------------------------------------------------
RSYNC=(rsync -rltc --delete --exclude .DS_Store --exclude __pycache__ --exclude '*.pyc'
  --exclude .pytest_cache)
changes=0
plan="$(
  for d in "${DIRS[@]}"; do
    # itemized lines that start with "." only say that a time stamp differs
    "${RSYNC[@]}" -n -i "$RELAY/$d/" "$REPO/$d/" | grep -v '^\.' | sed "s|^\([^ ]*\) |\1 $d/|" || true
  done
)"
list_change=0
if ! cmp -s "$RELAY/jun-scripts/skills.list" "$REPO/skills.list"; then list_change=1; fi
if [ -n "$plan" ]; then changes=1; printf '%s\n' "$plan"; fi
if [ "$list_change" -eq 1 ]; then changes=1; echo ">f skills.list"; fi

seen=""
if [ -f "$SEEN_FILE" ]; then seen="$(cat "$SEEN_FILE")"; fi
if [ "$(scripts_hash)" != "$seen" ]; then
  echo "sync: note: the relay's build scripts (link.sh, tools/) changed since the last review;"
  echo "  they are not mirrored. See ./sync-from-vault.sh --scripts-diff, then --scripts-seen."
fi

if [ "$changes" -eq 0 ]; then echo "sync: this repo already matches the relay"; exit 0; fi
if [ "$MODE" = dry ]; then
  echo "sync: dry run, nothing changed. To do it: ./sync-from-vault.sh --apply"
  exit 0
fi

# --- apply ---------------------------------------------------------------------------------
if ! git -C "$REPO" rev-parse --show-toplevel >/dev/null 2>&1; then
  echo "sync: refused: $REPO is not a git work tree (a sync is undone with git)" >&2; exit 1
fi
dirty="$(git -C "$REPO" status --porcelain -- "${DIRS[@]}" skills.list)"
if [ -n "$dirty" ]; then
  echo "sync: refused, nothing changed: uncommitted changes in the mirrored paths:" >&2
  printf '%s\n' "$dirty" | sed 's/^/  /' >&2
  exit 1
fi
for d in "${DIRS[@]}"; do
  mkdir -p "$REPO/$d"
  "${RSYNC[@]}" "$RELAY/$d/" "$REPO/$d/"
done
if [ "$list_change" -eq 1 ]; then cp "$RELAY/jun-scripts/skills.list" "$REPO/skills.list"; fi
for d in "${DIRS[@]}"; do
  while IFS= read -r -d '' f; do
    if [ "$(head -c 2 "$f")" = '#!' ]; then chmod +x "$f"; fi
  done < <(find "$REPO/$d" -type f -print0)
done
echo "sync: mirrored. Changes in the work tree:"
git -C "$REPO" status --short -- "${DIRS[@]}" skills.list | sed 's/^/  /'
echo "sync: next: ./setup.sh (dry run), review git diff, commit, ./setup.sh --apply"
