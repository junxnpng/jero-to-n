# Rebuild dist/ from the vault copy

The vault copy holds three folders: `jun-harness/` and `jun-skills/` (personal settings and
skills) and `jun-scripts/`: this note and the least needed to build them, `tools/merge.py`
(with `distctl.py`, `layers.py`, `srcfiles.py`), `skills.list` and `link.sh`. They build a
`dist/` with the personal settings and skills only. Needs bash and Python 3.11 or later
(on older Python, `pip install tomli`).

```
mkdir ai-tools && cd ai-tools                 # a new, empty folder
cp -a <vault copy>/jun-scripts/. .
cp -a <vault copy>/jun-harness <vault copy>/jun-skills .
python3 tools/merge.py --out dist             # builds dist/ and dist/MANIFEST
./link.sh --check --claude <home>/.claude --codex <home>/.codex   # what would change; changes nothing
./link.sh --claude <home>/.claude --codex <home>/.codex           # links them to dist/
```

Add `--agents-skills <home>/.agents/skills` (or use `./link.sh <home>` for all three) only
when a skill in `skills.list` has the `codex` target; otherwise `dist/.agents/skills` does not
exist and `link.sh` refuses that part.

- `merge.py` reads every file in the two folders (in a git work tree: only what git would
  commit) and replaces `dist/` only when it is empty or an untouched earlier build.
- `link.sh` refuses the real home folder unless given `--allow-real-home`; try a test home first.
- Merge rules and options: the header of `tools/merge.py` and `link.sh`.
