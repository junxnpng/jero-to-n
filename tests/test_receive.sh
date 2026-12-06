#!/usr/bin/env bash
# Tests for scripts/receive.sh on a temp copy of this repository and a fake vault folder C.
# Usage: tests/test_receive.sh
# Needs bash 3.2 or later, python3 3.9 or later and git. Works on Linux and macOS.
set -euo pipefail
# shellcheck source=tests/lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

W="$TMP/repo"   # B: copy of this repository
A="$TMP/a"      # A's version of the features (what A would put into C)
C="$TMP/c"      # the vault folder C
mkdir -p "$W" "$A"
copy_repo "$W"
export HOME="$TMP/home"
unset JERO_RELAY
mkdir -p "$HOME"
cd "$W"
R=(bash "$W/scripts/receive.sh" --from "$C" --repo "$W")
cp -R "$W/harness" "$W/skill" "$A/"

tree_b() { python3 "$W/tools/treehash.py" tree --repo "$W" "$1"; }
tree_a() { python3 "$W/tools/treehash.py" tree "$A/$1"; }
# make_c [--base F=H]... [--delete F=H]... F...: C holds A's folders of F, outbox.list, CHANGES.md
make_c() {
  local args=() feats=() f
  rm -rf "$C"; mkdir -p "$C"
  while [ $# -gt 0 ]; do
    case "$1" in
      --base|--delete) args+=("$1" "$2"); shift ;;
      *) feats+=("$1") ;;
    esac
    shift
  done
  for f in ${feats[@]+"${feats[@]}"}; do mkdir -p "$C/$(dirname "$f")"; cp -R "$A/$f" "$C/$f"; done
  python3 "$W/tools/treehash.py" --list --root "$A" ${args[@]+"${args[@]}"} ${feats[@]+"${feats[@]}"} > "$C/outbox.list"
  {
    echo "# Changes"
    for f in ${feats[@]+"${feats[@]}"}; do printf '\n## %s\nfrom: A\n## Change\nnote for %s\n' "$f" "$f"; done
  } > "$C/CHANGES.md"
}
redigest() {  # rewrite the digest line of C/outbox.list after an edit of its lines
  python3 - "$C/outbox.list" "$W/tools" <<'PYEOF'
import sys
sys.path.insert(0, sys.argv[2])
import outbox
p = sys.argv[1]
lines = open(p, encoding="utf-8").read().splitlines()[:-1]
open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n" + outbox.digest_line(lines) + "\n")
PYEOF
}
state() { snap "$W"; git -C "$W" rev-parse HEAD; git -C "$W" status --porcelain --untracked-files=all; }
commit_all() { gitc "$W" add -A; gitc "$W" commit -q -m "${1:-step}"; }
bases_of() { grep "^$1  " "$W/upstream/BASES" | awk '{print $2}'; }

# --- usage -------------------------------------------------------------------------------
n="no --from and no JERO_RELAY: usage error (exit 2)"
run bash "$W/scripts/receive.sh" --repo "$W"
if [ "$RC" -eq 2 ]; then ok "$n"; else no "$n"; fi

# --- add, change, delete -----------------------------------------------------------------
TDD0="$(tree_b skill/tdd)" COR0="$(tree_b skill/correct)"
echo "A's change" >> "$A/skill/tdd/SKILL.md"
mkdir -p "$A/skill/newone/bin"
printf 'description = "new"\nrequires = []\n' > "$A/skill/newone/feature.toml"
printf -- '---\nname: newone\n---\n' > "$A/skill/newone/SKILL.md"
printf '#!/bin/sh\necho hi\n' > "$A/skill/newone/bin/tool.sh"
make_c --base "skill/tdd=$TDD0" --delete "skill/correct=$COR0" skill/tdd skill/newone

n="dry run lists add, change and delete and changes nothing"
before="$(state)"
run "${R[@]}"
if [ "$RC" -eq 0 ] && has "receive: add skill/newone" && has "receive: change skill/tdd" \
  && has "receive: delete skill/correct" && has "dry run; nothing changed" && [ "$(state)" = "$before" ]; then ok "$n"; else no "$n"; fi

n="--apply writes, commits nothing, makes #! files executable, writes BASES"
head0="$(git rev-parse HEAD)"
run "${R[@]}" --apply
if [ "$RC" -eq 0 ] && [ "$(git rev-parse HEAD)" = "$head0" ] && [ -x skill/newone/bin/tool.sh ] \
  && [ ! -x skill/newone/SKILL.md ] && grep -q "A's change" skill/tdd/SKILL.md && [ ! -e skill/correct ] \
  && [ "$(bases_of skill/tdd)" = "$(tree_a skill/tdd)" ] && [ "$(bases_of skill/correct)" = deleted ] \
  && [ "$(bases_of skill/newone)" = "$(tree_a skill/newone)" ] \
  && has "next: review git diff; scripts/install.sh --apply"; then ok "$n"; else no "$n"; fi

n="a second --apply says nothing to do"
before="$(state)"
run "${R[@]}" --apply
if [ "$RC" -eq 0 ] && has "receive: nothing to do" && [ "$(state)" = "$before" ]; then ok "$n"; else no "$n"; fi
commit_all received

n="an already received entry plus a local change in B: nothing to do, no conflict"
echo "B's own change" >> skill/tdd/SKILL.md
commit_all "B change"
run "${R[@]}" --apply
if [ "$RC" -eq 0 ] && has "receive: nothing to do" && ! has "stop:"; then ok "$n"; else no "$n"; fi

n="B deleted a feature it had received; C still holds that tree: not added again"
git rm -rq skill/newone
commit_all "B deletes newone"
run "${R[@]}" --apply
if [ "$RC" -eq 0 ] && has "receive: nothing to do" && [ ! -e skill/newone ]; then ok "$n"; else no "$n"; fi

n="B deleted a feature that A changed since: changed on both sides (stop)"
echo "more from A" >> "$A/skill/newone/SKILL.md"
make_c --base "skill/newone=$(bases_of skill/newone)" skill/newone
before="$(state)"
run "${R[@]}" --apply
if [ "$RC" -eq 1 ] && has "stop: skill/newone changed on both sides" && [ "$(state)" = "$before" ]; then ok "$n"; else no "$n"; fi
run "${R[@]}" --apply --keep skill/newone
commit_all "keep newone deleted"

# --- conflicts, --take, --keep -----------------------------------------------------------
n="changed on both sides: stop with the diff and the change note"
echo "A again" >> "$A/skill/tdd/SKILL.md"
echo "A changes unslop" >> "$A/skill/unslop/SKILL.md"
echo "B changes unslop" >> skill/unslop/SKILL.md
commit_all "B changes unslop"
make_c --base "skill/tdd=$TDD0" --base "skill/unslop=$(tree_a skill/correct)" skill/tdd skill/unslop
before="$(state)"
run "${R[@]}" --apply
if [ "$RC" -eq 1 ] && has "stop: skill/tdd changed on both sides" && has "stop: skill/unslop changed on both sides" \
  && has "next: compare below, then scripts/receive.sh --apply --take skill/tdd, or --keep skill/tdd" \
  && has "+A again" && has "-B's own change" && has "note for skill/tdd" && [ "$(state)" = "$before" ]; then ok "$n"; else no "$n"; fi

n="two conflicts: --take X works while Y still conflicts; then --keep Y; then --apply has nothing to do"
run "${R[@]}" --apply --take skill/tdd
t1=$RC o1=$OUT
run "${R[@]}" --apply --keep skill/unslop
t2=$RC o2=$OUT
run "${R[@]}" --apply
if [ "$t1" -eq 0 ] && [ "$t2" -eq 0 ] && [ "$RC" -eq 0 ] && has "receive: nothing to do" \
  && grep -q "A again" skill/tdd/SKILL.md && ! grep -q "B's own change" skill/tdd/SKILL.md \
  && grep -q "B changes unslop" skill/unslop/SKILL.md && [ "$(bases_of skill/unslop)" = "$(tree_a skill/unslop)" ]; then ok "$n"
else OUT="$o1
$o2
$OUT"; no "$n"; fi
commit_all "resolved"

n="a delete line for a feature B changed since its base: stop; --keep records it; the next run has nothing to do"
echo "B changes tdd" >> skill/tdd/SKILL.md
commit_all "B changes tdd"
make_c --delete "skill/tdd=$(tree_a skill/tdd)"
before="$(state)"
run "${R[@]}" --apply
d1=$RC
same=0; if [ "$(state)" = "$before" ]; then same=1; fi
run "${R[@]}" --apply --keep skill/tdd
d2=$RC
run "${R[@]}" --apply
if [ "$d1" -eq 1 ] && [ "$same" -eq 1 ] && [ "$d2" -eq 0 ] && [ "$RC" -eq 0 ] && has "receive: nothing to do" \
  && [ -f skill/tdd/SKILL.md ] && [ "$(bases_of skill/tdd)" = "seen-delete:$(tree_a skill/tdd)" ]; then ok "$n"; else no "$n"; fi
commit_all "keep tdd"

n="a delete removes tracked files only; ignored files stay and are named"
mkdir -p skill/spec-interview/.venv
echo "local" > skill/spec-interview/.venv/x
make_c --delete "skill/spec-interview=$(tree_b skill/spec-interview)"
run "${R[@]}" --apply
if [ "$RC" -eq 0 ] && [ ! -e skill/spec-interview/SKILL.md ] && [ -f skill/spec-interview/.venv/x ] \
  && has "ignored files kept in skill/spec-interview"; then ok "$n"; else no "$n"; fi
commit_all "spec-interview deleted"

n="the same delete again with only ignored files left: nothing to do, no conflict"
run "${R[@]}" --apply
if [ "$RC" -eq 0 ] && has "receive: nothing to do" && ! has "changed on both sides"; then ok "$n"; else no "$n"; fi

n="a conflict shows source files only: B's ignored files and junk in C stay out of the output"
mkdir -p skill/unslop/.venv "$A/skill/unslop/__pycache__"
echo "LOCAL-ONLY-VALUE" > skill/unslop/.venv/token
echo "junk" > "$A/skill/unslop/__pycache__/a.pyc"
echo "B changes unslop again" >> skill/unslop/SKILL.md
commit_all "B changes unslop again"
echo "A changes unslop again" >> "$A/skill/unslop/SKILL.md"
make_c --base "skill/unslop=$(bases_of skill/unslop)" skill/unslop
run "${R[@]}" --apply
if [ "$RC" -eq 1 ] && has "stop: skill/unslop changed on both sides" && has "+A changes unslop again" \
  && ! has "LOCAL-ONLY-VALUE" && ! has ".venv" && ! has "stray"; then ok "$n"; else no "$n"; fi
run "${R[@]}" --apply --keep skill/unslop
rm -rf skill/unslop/.venv "$A/skill/unslop/__pycache__"
commit_all "keep unslop"

# --- stops: exit 1, repo and git state unchanged -----------------------------------------
stop_case() {  # $1 = name, $2 = text the output must hold; C is set up
  local before
  before="$(state)"
  run "${R[@]}" --apply
  if [ "$RC" -eq 1 ] && has "stop: " && has "$2" && [ "$(state)" = "$before" ]; then ok "$1"; else no "$1"; fi
}
reset_a() { rm -rf "$A"; mkdir -p "$A"; cp -R "$W/harness" "$W/skill" "$A/"; }
reset_a
echo "A change" >> "$A/skill/unslop/SKILL.md"
B_UNSLOP="$(tree_b skill/unslop)"

make_c --base "skill/unslop=$B_UNSLOP" skill/unslop
rm "$C/skill/unslop/LICENSE"
stop_case "stop: a listed file is missing in C" "vault not fully synced"
make_c --base "skill/unslop=$B_UNSLOP" skill/unslop
echo "late" >> "$C/skill/unslop/README.md"
stop_case "stop: a listed file has another hash" "vault not fully synced"
make_c --base "skill/unslop=$B_UNSLOP" skill/unslop
echo x > "$C/skill/unslop/extra.md"
stop_case "stop: an unlisted file inside a listed feature" "not in outbox.list: skill/unslop/extra.md"
make_c --base "skill/unslop=$B_UNSLOP" skill/unslop
python3 - "$C/outbox.list" <<'PYEOF'
import sys
p = sys.argv[1]
t = open(p).read().replace("# digest sha256:", "# digest sha256:0")
open(p, "w").write(t)
PYEOF
stop_case "stop: a bad digest line" "digest does not match"
make_c --base "skill/unslop=$B_UNSLOP" skill/unslop
sed 's#  skill/unslop/README.md#  skill/unslop/../README.md#' "$C/outbox.list" > "$C/l" && mv "$C/l" "$C/outbox.list"; redigest
stop_case "stop: a .. path" "unsafe path"
make_c --base "skill/unslop=$B_UNSLOP" skill/unslop
sed 's#  skill/unslop/README.md#  /skill/unslop/README.md#' "$C/outbox.list" > "$C/l" && mv "$C/l" "$C/outbox.list"; redigest
stop_case "stop: an absolute path" "unsafe path"
make_c --base "skill/unslop=$B_UNSLOP" skill/unslop
grep 'skill/unslop/README.md' "$C/outbox.list" | sed 's#README.md#readme.md#' > "$C/extra"
python3 - "$C/outbox.list" "$C/extra" <<'PYEOF'
import sys
p, e = sys.argv[1], sys.argv[2]
lines = open(p).read().splitlines()
lines.insert(-1, open(e).read().strip())
open(p, "w").write("\n".join(lines) + "\n")
PYEOF
redigest
stop_case "stop: two paths equal case-folded" "differ only in case"
make_c --base "skill/unslop=$B_UNSLOP" skill/unslop
ln -s SKILL.md "$C/skill/unslop/link.md"
stop_case "stop: a symlink in C" "symlink"
make_c --base "skill/unslop=$B_UNSLOP" skill/unslop
nonascii="skill/unslop/caf$(printf '\303\251').md"
cp "$C/skill/unslop/README.md" "$C/$nonascii"
python3 - "$C/outbox.list" "$C/$nonascii" "$nonascii" <<'PYEOF'
import hashlib, sys
p, f, rel = sys.argv[1:]
lines = open(p, encoding="utf-8").read().splitlines()
lines.insert(-1, hashlib.sha256(open(f, "rb").read()).hexdigest() + "  " + rel)
open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
PYEOF
redigest
stop_case "stop: a non-ASCII name" "printable ASCII"
mkdir -p "$TMP/elsewhere"
ln -s "$TMP/elsewhere" skill/unslop/ref
commit_all "B link"
mkdir -p "$A/skill/unslop/ref"; echo x > "$A/skill/unslop/ref/a.md"; rm -f "$A/skill/unslop/ref/.keep"
make_c --base "skill/unslop=$(tree_b skill/unslop 2>/dev/null || echo none)" skill/unslop
stop_case "stop: a written path whose parent in B is a symlink" "skill/unslop/ref is a symlink in B"
git rm -q skill/unslop/ref; commit_all "rm link"; rm -r "$A/skill/unslop/ref"
B_UNSLOP="$(tree_b skill/unslop)"
mkdir -p "$A/skill/unslop/.venv"; echo x > "$A/skill/unslop/.venv/a.txt"
make_c --base "skill/unslop=$B_UNSLOP" skill/unslop
stop_case "stop: a path that B's git ignores" "ignored by git"
rm -r "$A/skill/unslop/.venv"
printf 'key: %s\n' "xox""b-""1234567890-abcdefghij" >> "$A/skill/unslop/README.md"
make_c --base "skill/unslop=$B_UNSLOP" skill/unslop
stop_case "stop: a secret in C (the match is not printed)" "secret in"
if has "1234567890-abcdefghij"; then no "the secret itself is not printed"; else ok "the secret itself is not printed"; fi
reset_a
echo "A change" >> "$A/skill/unslop/SKILL.md"
make_c --base "skill/unslop=$B_UNSLOP" skill/unslop
echo "uncommitted" >> skill/unslop/README.md
stop_case "stop: an uncommitted change in a written feature" "uncommitted change in skill/unslop"
git checkout -q -- skill/unslop/README.md
echo "note" > skill/unslop/my-notes.txt
stop_case "stop: an untracked file in a written feature" "uncommitted change in skill/unslop"
rm skill/unslop/my-notes.txt

n="--apply with an uncommitted upstream/BASES still works (BASES is not a change in the way)"
echo "# local edit" >> upstream/BASES
run "${R[@]}" --apply
if [ "$RC" -eq 0 ] && grep -q "A change" skill/unslop/SKILL.md; then ok "$n"; else no "$n"; fi
commit_all "unslop"

n="warnings: a feature without a CHANGES.md section, a folder in C not in outbox.list"
echo "again" >> "$A/skill/unslop/SKILL.md"
make_c --base "skill/unslop=$(tree_b skill/unslop)" skill/unslop
echo "# Changes" > "$C/CHANGES.md"
mkdir -p "$C/skill/stray"; echo x > "$C/skill/stray/SKILL.md"
run "${R[@]}"
if [ "$RC" -eq 0 ] && has "warning: no section for skill/unslop in CHANGES.md" \
  && has "warning: $C/skill/stray is not in outbox.list"; then ok "$n"; else no "$n"; fi

finish
