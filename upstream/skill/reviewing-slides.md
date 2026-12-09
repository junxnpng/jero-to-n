# skill/reviewing-slides
from: B
date: 2026-12-06
source: 9ba94b7
base: none
tree: 3d07c21ed63a2525d02b1d123b84bdbca3a054a9fd709353a02eb99883cd13ee
## Change
`<bundle>` (the making-slides folder) was `realpath <this dir>/../..`, right only while
this skill lived in `making-slides/skills/reviewing-slides/`. As a sibling of `making-slides` that is
the repository root. It is now `${CLAUDE_CONFIG_DIR:-~/.claude}/skills/making-slides`, the
installed parent skill.
## Check
With `making-slides` and this skill installed side by side in `~/.claude/skills/`:
`test -x ~/.claude/skills/making-slides/scripts/render_deck.sh`, and the skill's script
calls run from `<bundle>/scripts/`.
