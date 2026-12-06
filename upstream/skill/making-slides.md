# skill/making-slides
from: B
date: 2026-12-06
source: 9ba94b7
base: none
tree: 08102182defffbfae533d41936dbf1ae9b16760cb2bdacc0b32b311467589f6f
## Change
Stale paths after the sub-skills became siblings of `making-slides`: `scripts/build_deck.py`
and `scripts/make_sample_profile.py` (docstrings) and `slidekit/config.py` (a help text)
named `skills/building-decks/...`; they now name the building-decks skill.
`tests/test_skill_meta.py` and `tests/test_portable.py` looked for the sub-skills in
`skills/*/`; they now check the four sibling folders (`../outlining-talks`, ...), so the
sub-skills keep their frontmatter, forbidden-word and absolute-path checks. `README.md`
explains the `<bundle>` path of the sub-skills. Skill text otherwise unchanged; the
description that fails `test_frontmatter[making-slides]` ("Use to") is left as it is.
## Check
`<python> -m pytest -q tests` in the skill folder with the four sub-skills beside it: all
pass except `test_frontmatter[making-slides]` (pre-existing); `-v` shows
`test_frontmatter[building-decks]` and the other three sub-skills.
