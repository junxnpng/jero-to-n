# skill/building-decks
from: B
date: 2026-12-06
source: 9ba94b7
base: none
tree: c7c120a0c2f1c65e6608417ea1f9c3c3d7ba434c7de82c71ecfd5ec1ff2fc1bc
## Change
`<bundle>` (the making-slides folder) was `realpath <this dir>/../..`, right only while
this skill lived in `making-slides/skills/building-decks/`. As a sibling of `making-slides` that is
the repository root. It is now `${CLAUDE_CONFIG_DIR:-~/.claude}/skills/making-slides`, the
installed parent skill. The sample-profile script is named `<bundle>/scripts/make_sample_profile.py` in `SKILL.md` and `reference/profile-format.md` (it was a bare `scripts/...`, which is not in this skill).
## Check
With `making-slides` and this skill installed side by side in `~/.claude/skills/`:
`test -x ~/.claude/skills/making-slides/scripts/render_deck.sh`, and the skill's script
calls run from `<bundle>/scripts/`.
