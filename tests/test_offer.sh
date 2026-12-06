#!/usr/bin/env bash
# Tests for scripts/offer.sh on a temp copy of this repository.
# Usage: tests/test_offer.sh
# Needs bash 3.2 or later, python3 3.9 or later and git. Works on Linux and macOS.
set -euo pipefail
# shellcheck source=tests/lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

W="$TMP/repo"
mkdir -p "$W"
copy_repo "$W"
export HOME="$TMP/home"
mkdir -p "$HOME"
cd "$W"
O=(bash "$W/scripts/offer.sh" --repo "$W")
state() { snap "$W"; git -C "$W" status --porcelain --untracked-files=all; }
commit_all() { gitc "$W" add -A; gitc "$W" commit -q -m "${1:-step}"; }
tree_b() { python3 "$W/tools/treehash.py" tree --repo "$W" "$1"; }
field() { sed -n "s/^$2: //p" "$W/upstream/$1.md"; }
bases_of() { grep "^$1  " "$W/upstream/BASES" | awk '{print $2}'; }
# Offers already in this repository's upstream/ are copied too; the counts below add to them.
pre="$(find "$W/upstream/harness" "$W/upstream/skill" -maxdepth 1 -name '*.md' 2>/dev/null | wc -l | tr -d ' ')"

n="usage: no feature is a usage error (exit 2)"
run "${O[@]}"
if [ "$RC" -eq 2 ]; then ok "$n"; else no "$n"; fi

n="--dry-run changes nothing"
before="$(state)"
run "${O[@]}" --dry-run skill/tdd
if [ "$RC" -eq 0 ] && has "dry run; nothing changed" && [ "$(state)" = "$before" ]; then ok "$n"; else no "$n"; fi

n="offer skill/tdd makes the copy and a note with base none and a TODO body"
run "${O[@]}" skill/tdd
if [ "$RC" -eq 0 ] && cmp -s skill/tdd/SKILL.md upstream/skill/tdd/SKILL.md && [ -f upstream/skill/tdd/LICENSE ] \
  && [ "$(field skill/tdd base)" = none ] && [ "$(field skill/tdd tree)" = "$(tree_b skill/tdd)" ] \
  && [ "$(field skill/tdd from)" = B ] && [ "$(field skill/tdd source)" = "$(git rev-parse --short HEAD)" ] \
  && grep -q '^TODO: describe the change$' upstream/skill/tdd.md && grep -q '^# skill/tdd$' upstream/skill/tdd.md; then ok "$n"; else no "$n"; fi

n="--check fails while the note says TODO"
run "${O[@]}" --check
if [ "$RC" -eq 1 ] && has "skill/tdd: the note still says TODO"; then ok "$n"; else no "$n"; fi

n="a second offer keeps the note body and updates the fields"
printf '## Change\nBetter wording.\n## Check\nRead it.\n' > "$TMP/body"
python3 - upstream/skill/tdd.md "$TMP/body" <<'PYEOF'
import sys
p, b = sys.argv[1], sys.argv[2]
head = open(p).read().split("## Change")[0]
open(p, "w").write(head + open(b).read())
PYEOF
commit_all "offer tdd"
echo "more" >> skill/tdd/SKILL.md
run "${O[@]}" skill/tdd
if [ "$RC" -eq 0 ] && grep -q '^Better wording.$' upstream/skill/tdd.md && ! grep -q TODO upstream/skill/tdd.md \
  && [ "$(field skill/tdd source)" = "$(git rev-parse --short HEAD)-dirty" ] \
  && [ "$(field skill/tdd tree)" = "$(tree_b skill/tdd)" ] && cmp -s skill/tdd/SKILL.md upstream/skill/tdd/SKILL.md; then ok "$n"; else no "$n"; fi
commit_all "tdd change"

n="--check passes with a written note"
run "${O[@]}" --check
if [ "$RC" -eq 0 ] && has "ok ($((pre + 1)) offered)"; then ok "$n"; else no "$n"; fi

n="--check fails after the source changes"
echo "later" >> skill/tdd/SKILL.md
run "${O[@]}" --check
if [ "$RC" -eq 1 ] && has "skill/tdd: the source changed since the offer"; then ok "$n"; else no "$n"; fi
git checkout -q -- skill/tdd/SKILL.md

n="--note FILE replaces the body"
printf '## Change\nFrom a file.\n## Check\nx\n' > "$TMP/note"
run "${O[@]}" skill/unslop --note "$TMP/note"
if [ "$RC" -eq 0 ] && grep -q '^From a file.$' upstream/skill/unslop.md; then ok "$n"; else no "$n"; fi
commit_all "offer unslop"

n="a secret in the feature: exit 1, nothing written"
printf 'key: %s\n' "xox""b-""1234567890-abcdefghij" >> skill/correct/SKILL.md
commit_all "secret"
before="$(state)"
run "${O[@]}" skill/correct
if [ "$RC" -eq 1 ] && has "secret in" && ! has "1234567890-abcdefghij" && [ "$(state)" = "$before" ]; then ok "$n"; else no "$n"; fi
gitc "$W" revert --no-edit HEAD >/dev/null

n="a secret in the --note file: exit 1, nothing written"
printf '## Change\n%s\n' "xox""b-""1234567890-abcdefghij" > "$TMP/badnote"
before="$(state)"
run "${O[@]}" skill/correct --note "$TMP/badnote"
if [ "$RC" -eq 1 ] && has "secret in $TMP/badnote" && [ "$(state)" = "$before" ]; then ok "$n"; else no "$n"; fi

n="an untracked file in the feature: exit 1, named"
echo "draft" > skill/correct/draft.md
before="$(state)"
run "${O[@]}" skill/correct
if [ "$RC" -eq 1 ] && has "untracked file in skill/correct: skill/correct/draft.md" && [ "$(state)" = "$before" ]; then ok "$n"; else no "$n"; fi
rm skill/correct/draft.md

n="--clear of a feature that is not offered: exit 1"
before="$(state)"
run "${O[@]}" --clear skill/correct
if [ "$RC" -eq 1 ] && [ "$(state)" = "$before" ]; then ok "$n"; else no "$n"; fi

n="--clear --dry-run changes nothing"
run "${O[@]}" --dry-run --clear skill/tdd
if [ "$RC" -eq 0 ] && [ "$(state)" = "$before" ]; then ok "$n"; else no "$n"; fi

n="--clear skill/tdd removes its copy and note only and sets its BASES line to the offered tree"
offered="$(field skill/tdd tree)"
rest_before="$(snap "$W/upstream/skill/unslop" "$W/upstream/skill/unslop.md" "$W/upstream/README.md" "$W/skill")"
run "${O[@]}" --clear skill/tdd
if [ "$RC" -eq 0 ] && [ ! -e upstream/skill/tdd ] && [ ! -e upstream/skill/tdd.md ] && [ "$(bases_of skill/tdd)" = "$offered" ] \
  && [ "$(snap "$W/upstream/skill/unslop" "$W/upstream/skill/unslop.md" "$W/upstream/README.md" "$W/skill")" = "$rest_before" ] \
  && [ -z "$(bases_of skill/unslop)" ]; then ok "$n"; else no "$n"; fi
commit_all "clear tdd"

# --- offer, then A takes and changes it, then B receives, then --clear (review N-M6) ------
n="offer -> A changes it -> receive -> --clear keeps BASES -> B changes it -> receive: nothing to do"
C="$TMP/c" A="$TMP/a"
offered="$(field skill/unslop tree)"
mkdir -p "$A/skill"; cp -R upstream/skill/unslop "$A/skill/unslop"
echo "A improves it" >> "$A/skill/unslop/SKILL.md"
mkdir -p "$C/skill"; cp -R "$A/skill/unslop" "$C/skill/unslop"
python3 "$W/tools/treehash.py" --list --root "$A" --base "skill/unslop=$offered" skill/unslop > "$C/outbox.list"
printf '## skill/unslop\nA took it and improved it\n' > "$C/CHANGES.md"
R=(bash "$W/scripts/receive.sh" --repo "$W" --from "$C")
run "${R[@]}" --apply
r1=$RC
commit_all "received unslop"
hA="$(bases_of skill/unslop)"
run "${O[@]}" --clear skill/unslop
c1=$RC
commit_all "clear unslop"
echo "B changes it again" >> skill/unslop/SKILL.md
commit_all "B unslop"
run "${R[@]}" --apply
if [ "$r1" -eq 0 ] && [ "$c1" -eq 0 ] && [ "$hA" = "$(python3 "$W/tools/treehash.py" tree "$A/skill/unslop")" ] \
  && [ "$(bases_of skill/unslop)" = "$hA" ] && [ "$RC" -eq 0 ] && has "receive: nothing to do"; then ok "$n"; else no "$n"; fi

finish
