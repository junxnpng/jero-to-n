#!/usr/bin/env bash
# Bring the personal settings from the vault relay folder into this repo's work tree.
# Usage: ./sync-from-vault.sh [--apply] [--relay DIR]
#        ./sync-from-vault.sh --scripts-diff | --scripts-seen [--relay DIR]
#        ./sync-from-vault.sh --keep PATH [--relay DIR]
#   (no option)     dry run: list what would be added, changed or deleted here. Changes nothing.
#   --apply         mirror the relay into the work tree. Nothing is committed.
#   --scripts-diff  show how the relay's build scripts differ from this repo's. Changes nothing.
#   --scripts-seen  record the relay's build scripts as reviewed (writes .relay-scripts.sha256).
#   --keep PATH     keep this repo's own version of one mirrored file (PATH from the top of
#                   this repo, e.g. jun-skills/<skill>/scripts/x.py): a sync no longer writes
#                   or deletes it. Records the relay's version of it in .relay-kept.sha256.
#   --relay DIR     the relay folder: it holds jun-harness/, jun-skills/ and jun-scripts/
#                   (default: $JERO_RELAY; there is no built-in path).
# Mirrored:     jun-harness/, jun-skills/ (deletions included) and skills.list (jun-scripts/).
# Not mirrored: link.sh and tools/. This repo keeps its own versions (they also run on macOS).
#               When the relay's versions change, every run says so until --scripts-seen.
#               mac-harness/ is this repo's own layer and is never touched. It holds this
#               repo's copy of the jflow config: when the mirrored one
#               (jun-harness/claude/jflow/config.json) changes, the run says so.
# Local folders: a folder under jun-harness/ named in harness-local.list is this repo's own
#               (a spec or plan of a tool not built yet). A sync never writes or deletes
#               it, also when the relay holds a folder of that name (the run says so), and
#               its uncommitted files do not stop --apply.
# Kept files:   a mirrored file this node has to change (a script that names a Linux-only
#               tool) is listed in .relay-kept.sha256 by --keep. Every run then says when
#               the relay's version of it changed since (compare, carry over, --keep again),
#               when the relay dropped it, and when both are equal again (remove its line;
#               the fix reached the source). To stop keeping a file, delete its line.
# Files that git ignores in the mirrored folders (a .venv, caches) are left alone: they are
# not sources, and git could not bring them back.
# Checked before anything is written:
#   - the relay holds its three folders and their key files. This catches a vault that is
#     not synced at all, not every half-synced one: read the dry run's "deleting" lines;
#   - no relay file holds a secret (the shapes of this repo's
#     jun-harness/claude/hooks/secret_guard.py); this repo is public;
#   - with --apply: the mirrored paths have no uncommitted change, so one command undoes a
#     sync:  git restore --staged --worktree jun-harness jun-skills skills.list && git clean -fd jun-harness jun-skills
#     With local folders that are not committed, add  -e /jun-harness/NAME/  to git clean
#     for each name in harness-local.list: git clean would delete them otherwise.
# After --apply, files that start with #! are made executable (the relay drops that bit).
# Next: ./setup.sh (dry run), review `git diff`, commit, ./setup.sh --apply.
# Needs bash 3.2 or later, python3, rsync and git. Works on Linux and macOS.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && env pwd -P)"
export PYTHONDONTWRITEBYTECODE=1  # a dry run writes nothing, not even a bytecode cache
MODE=dry RELAY="${JERO_RELAY:-}" KEEP=""
usage() {
  echo "usage: $0 [--apply | --scripts-diff | --scripts-seen | --keep PATH] [--relay DIR]" >&2
  exit 2
}
while [ $# -gt 0 ]; do
  case "$1" in
    --apply) MODE=apply ;;
    --scripts-diff) MODE=scripts-diff ;;
    --scripts-seen) MODE=scripts-seen ;;
    --keep) [ $# -ge 2 ] && [ -n "$2" ] || usage; MODE=keep; KEEP="$2"; shift ;;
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
# Folders under jun-harness/ that are this repo's own: never mirrored (harness-local.list).
if ! LOCAL_OUT="$("$PY" "$REPO/tools/localdirs.py" --repo "$REPO")"; then
  echo "sync: refused: cannot read harness-local.list; nothing changed" >&2; exit 1
fi
LOCAL_DIRS=()
while IFS= read -r name; do
  if [ -n "$name" ]; then LOCAL_DIRS+=("$name"); fi
done <<EOF
$LOCAL_OUT
EOF
KEPT_FILE="$REPO/.relay-kept.sha256"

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

kept() {  # the mirrored files this repo keeps its own version of ($KEPT_FILE)
  #   kept excludes DIR  one anchored rsync pattern per kept file below DIR
  #   kept notes         what the user should know about each kept file
  #   kept add PATH      record the relay's version of PATH (a new line, or a refreshed one)
  "$PY" - "$REPO" "$RELAY" "$KEPT_FILE" "$@" <<'PYEOF'
import hashlib, os, sys
repo, relay, listfile, mode, *rest = sys.argv[1:]
DIRS = ("jun-harness", "jun-skills")
NAME = os.path.basename(listfile)

def refuse(msg):
    sys.stderr.write(f"sync: refused: {msg}\n")
    sys.exit(1)

def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()

def plain_file(path):
    return os.path.isfile(path) and not os.path.islink(path)

def check_path(rel, where):
    parts = rel.split("/")
    if (len(parts) < 2 or parts[0] not in DIRS or any(p in ("", ".", "..") for p in parts)
            or any(c in rel for c in "*?[\\\n") or rel != rel.strip()):
        refuse(f"{where}: {rel!r} is not a plain file path below {' or '.join(DIRS)}")

def read():
    entries = {}
    if not os.path.lexists(listfile):
        return entries
    if not plain_file(listfile):
        refuse(f"{NAME} is not a plain file")
    with open(listfile, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.rstrip("\n")
            if not line.strip() or line.startswith("#"):
                continue
            digest, sep, rel = line.partition("  ")
            if not sep or len(digest) != 64 or set(digest) - set("0123456789abcdef"):
                refuse(f"{NAME}:{n}: expected '<sha256>  <path>'")
            check_path(rel, f"{NAME}:{n}")
            if rel in entries:
                refuse(f"{NAME}:{n}: {rel} is listed twice")
            entries[rel] = digest
    return entries

entries = read()
if mode == "excludes":
    for rel in entries:
        top, below = rel.split("/", 1)
        if top == rest[0]:
            print("/" + below)
elif mode == "notes":
    for rel, digest in entries.items():
        here, there = os.path.join(repo, rel), os.path.join(relay, rel)
        if not plain_file(here):
            print(f"sync: note: kept file {rel} is missing here. Restore it, or delete its line\n"
                  f"  in {NAME} to mirror the relay's version again.")
        elif not plain_file(there):
            print(f"sync: note: the relay no longer has {rel}; this repo keeps its own version.")
        elif sha(here) == sha(there):
            print(f"sync: note: kept file {rel} equals the relay's again:\n"
                  f"  delete its line in {NAME}.")
        elif sha(there) != digest:
            print(f"sync: note: the relay changed {rel} since this repo's version was made.\n"
                  f"  Compare: diff -u '{here}' '{there}'\n"
                  f"  Carry over what applies, then: ./sync-from-vault.sh --keep {rel}")
    if entries:
        print(f"sync: {len(entries)} kept file(s) are not mirrored ({NAME})")
elif mode == "add":
    rel = rest[0]
    check_path(rel, "--keep")
    for root, label in ((repo, "this repo"), (relay, "the relay")):
        if not plain_file(os.path.join(root, rel)):
            refuse(f"--keep: {rel} is not a plain file in {label}")
    entries[rel] = sha(os.path.join(relay, rel))
    tmp = listfile + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("# Mirrored files this repo keeps its own version of (sync-from-vault.sh --keep).\n"
                "# <sha256 of the relay's version when this repo's version was made>  <path>\n")
        for path in sorted(entries):
            f.write(f"{entries[path]}  {path}\n")
    os.replace(tmp, listfile)
    print(f"sync: {rel} is kept: a sync no longer writes or deletes it ({NAME})")
else:
    refuse(f"kept: unknown mode {mode}")
PYEOF
}
if [ "$MODE" = keep ]; then
  kept add "$KEEP"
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
TMP="$(mktemp -d)"  # on its own line: a failure stops the script here
if [ -z "$TMP" ] || [ ! -d "$TMP" ]; then echo "sync: mktemp gave no folder" >&2; exit 1; fi
TMP="$(cd "$TMP" && env pwd -P)"
trap 'rm -rf -- "$TMP"' EXIT
IN_GIT=0
if git -C "$REPO" rev-parse --show-toplevel >/dev/null 2>&1; then IN_GIT=1; fi

excludes_for() {  # $1 = mirrored folder: write $TMP/excl.$1, one rsync pattern per ignored path
  : > "$TMP/excl.$1"
  [ "$IN_GIT" -eq 1 ] || return 0
  git -C "$REPO" ls-files -z --others --ignored --exclude-standard --directory -- "$1" > "$TMP/ign.$1"
  "$PY" - "$1" "$TMP/ign.$1" > "$TMP/excl.$1" <<'PYEOF'
import sys
d = sys.argv[1]
with open(sys.argv[2], "rb") as f:
    raw = f.read()
for item in raw.split(b"\0"):
    if not item:
        continue
    rel = item.decode("utf-8", errors="surrogateescape")[len(d):]  # "/sub/.venv/": anchored
    if any(c in rel for c in "*?[\\\n"):
        sys.stderr.write(f"sync: refused: an ignored path holds a pattern character: {d}{rel!r}\n")
        sys.exit(1)
    print(rel)
PYEOF
}

RSYNC=(rsync -rltc --delete --exclude .DS_Store --exclude __pycache__ --exclude '*.pyc'
  --exclude .pytest_cache)
changes=0
: > "$TMP/plan"
for d in "${DIRS[@]}"; do
  excludes_for "$d"
  kept excludes "$d" >> "$TMP/excl.$d"
  if [ "$d" = jun-harness ]; then
    for name in ${LOCAL_DIRS[@]+"${LOCAL_DIRS[@]}"}; do printf '/%s/\n' "$name" >> "$TMP/excl.$d"; done
  fi
  if ! "${RSYNC[@]}" --exclude-from "$TMP/excl.$d" -n -i "$RELAY/$d/" "$REPO/$d/" \
    > "$TMP/items" 2> "$TMP/rsync.err"; then
    echo "sync: rsync failed for $d; nothing changed" >&2
    sed 's/^/  /' "$TMP/rsync.err" >&2
    exit 1
  fi
  # Itemized lines that start with "." only say that a time stamp differs. GNU rsync puts
  # several blanks after "*deleting", openrsync one.
  { grep -v '^\.' "$TMP/items" || true; } | sed -E "s|^([^ ]+) +|\\1 $d/|" >> "$TMP/plan"
done
list_change=0
if ! cmp -s "$RELAY/jun-scripts/skills.list" "$REPO/skills.list"; then list_change=1; fi
if [ -s "$TMP/plan" ]; then changes=1; cat "$TMP/plan"; fi
if [ "$list_change" -eq 1 ]; then changes=1; echo ">f skills.list"; fi
if grep -q ' jun-harness/claude/jflow/config\.json$' "$TMP/plan"; then
  echo "sync: note: the mirrored jflow config changes. This repo links its own copy,"
  echo "  mac-harness/claude/jflow/config.mac.json: carry over what applies here."
fi
kept notes
for name in ${LOCAL_DIRS[@]+"${LOCAL_DIRS[@]}"}; do
  if [ -e "$RELAY/jun-harness/$name" ]; then
    echo "sync: note: the relay holds jun-harness/$name, which is this repo's own folder"
    echo "  (harness-local.list): it is not mirrored."
  fi
done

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
if [ "$IN_GIT" -eq 0 ]; then
  echo "sync: refused: $REPO is not a git work tree (a sync is undone with git)" >&2; exit 1
fi
NOT_LOCAL=()  # pathspecs that leave this repo's own folders out of the checks below
for name in ${LOCAL_DIRS[@]+"${LOCAL_DIRS[@]}"}; do NOT_LOCAL+=(":(exclude)jun-harness/$name"); done
dirty="$(git -C "$REPO" status --porcelain -- "${DIRS[@]}" skills.list ${NOT_LOCAL[@]+"${NOT_LOCAL[@]}"})"
if [ -n "$dirty" ]; then
  echo "sync: refused, nothing changed: uncommitted changes in the mirrored paths:" >&2
  printf '%s\n' "$dirty" | sed 's/^/  /' >&2
  exit 1
fi
for d in "${DIRS[@]}"; do
  "${RSYNC[@]}" --exclude-from "$TMP/excl.$d" "$RELAY/$d/" "$REPO/$d/"
done
if [ "$list_change" -eq 1 ]; then cp "$RELAY/jun-scripts/skills.list" "$REPO/skills.list"; fi
for d in "${DIRS[@]}"; do
  PRUNE=()  # this repo's own folders are not the sync's to change
  if [ "$d" = jun-harness ]; then
    for name in ${LOCAL_DIRS[@]+"${LOCAL_DIRS[@]}"}; do PRUNE+=(-path "$REPO/$d/$name" -prune -o); done
  fi
  while IFS= read -r -d '' f; do
    if [ "$(head -c 2 "$f")" = '#!' ]; then chmod +x "$f"; fi
  done < <(find "$REPO/$d" ${PRUNE[@]+"${PRUNE[@]}"} -type f -print0)
done
echo "sync: mirrored. Changes in the work tree:"
git -C "$REPO" status --short -- "${DIRS[@]}" skills.list ${NOT_LOCAL[@]+"${NOT_LOCAL[@]}"} | sed 's/^/  /'
echo "sync: next: ./setup.sh (dry run), review git diff, commit, ./setup.sh --apply"
