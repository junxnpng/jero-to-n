# jero-to-n

My AI harness, built from zero to n. Skills, harness, and settings - stacked one layer at a time.

This repo holds my personal Claude Code settings and the two scripts that put them to use on
a machine. Clone it, run `./setup.sh`, and the Claude config folder links to a build of these
sources.

## Set up a machine

```
git clone https://github.com/junxnpng/jero-to-n.git && cd jero-to-n
./setup.sh                              # dry run: shows the plan, changes nothing
./setup.sh --apply --backup-existing    # build dist/ and link ~/.claude to it
./setup.sh --check                      # exit 0 when everything is in place
```

Needs bash 3.2 or later and python3 3.9 or later. Works on Linux and macOS. The status line
also needs `jq`.

- The build (`tools/merge.py`) writes `dist/`; `link.sh` makes one link per entry:
  `~/.claude/<entry> -> dist/.claude/<entry>`. `skills/` and `agents/` stay real folders with
  one link per skill or agent. Sessions, history and caches stay in `~/.claude`.
- Nothing is overwritten. An entry that is in the way (a new install always has a
  `settings.json`) stops the run, or with `--backup-existing` is moved to
  `~/.claude/link-backups/<time>/`.
- `--claude DIR` (or `CLAUDE_CONFIG_DIR`) names another config folder, for example a test one.
- The links hold the absolute path of `dist/`. After moving this repo, run
  `./setup.sh --apply --backup-existing` again: the old links are moved to the backup folder.
- Undo: remove the links the run printed and move the backup folder's entries back.

Update a machine later: `git pull && ./setup.sh` (read the plan) and `./setup.sh --apply`.

### When a tool writes into dist/

`~/.claude/settings.json` is a link into `dist/`. A tool that saves a setting through that
link changes `dist/`, and the next build refuses to replace a changed `dist/`. `./setup.sh`
shows which files changed. Move what you want to keep into `jun-harness/`, then run
`./setup.sh --apply --reset-dist`; the changed folder is kept as `dist.replaced-<time>/`.

## Layout

```
setup.sh              build + link (dry run by default)
sync-from-vault.sh    bring new settings from the vault relay folder (dry run by default)
link.sh               link a config folder to dist/           (used by setup.sh)
tools/                merge.py builds dist/; distctl.py checks it against dist/MANIFEST
skills.list           which skills are built, and for which tool
harness-local.list    folders under jun-harness/ that are this repo's own: not built, not synced
jun-harness/          AGENTS.md and claude/: settings.json, agents, hooks, rules, status line, jflow
jun-skills/           skills (see jun-skills/README.md)
mac-harness/          this repo's own layer, merged over jun-harness/: the jflow config
tests/                test_build_link.sh, test_setup.sh: run on a temp copy and test homes
dist/                 build output, not committed
```

## Where the settings come from

The sources are edited in another repo, which mirrors its personal part into a relay folder
in my notes vault (`jun-harness/`, `jun-skills/`, `jun-scripts/`). On a machine that has the
vault:

```
export JERO_RELAY="<vault>/1_jero_to_n"     # or pass --relay DIR
./sync-from-vault.sh             # dry run: added, changed, deleted files
./sync-from-vault.sh --apply     # mirror into the work tree; commits nothing
./setup.sh                       # what the new sources change in dist/ and the links
git add -A && git commit && git push
./setup.sh --apply
```

- Mirrored: `jun-harness/`, `jun-skills/` (deletions included) and `skills.list`. Do not edit
  them here: the next sync replaces them. The exception is a kept file.
- Kept files: a mirrored file this machine has to change (a script that names a Linux-only
  tool) is registered with `./sync-from-vault.sh --keep <path>` and then edited here. A sync
  no longer writes or deletes it. `.relay-kept.sha256` holds the list with the relay's version
  each one was made from, so every sync says when the relay changed a kept file since
  (compare, carry over, `--keep` again) and when both are equal again (delete its line: the
  fix reached the source). Keep the list short: send each change to the source repo too.
- Local folders: a folder under `jun-harness/` named in `harness-local.list` (now `jreview`
  and `jverify`: specs and plans of tools not built yet) is this repo's own. It is not built
  into `dist/` and a sync neither writes nor deletes it, committed or not. Any other new
  folder under `jun-harness/` still stops the build.
- Not mirrored: `mac-harness/` (this repo's own layer; see jflow below), `link.sh` and `tools/`. This repo keeps its own versions, which also run on
  macOS (bash 3.2, BSD find, no getent, case-insensitive file system, `.DS_Store`). When the
  relay's versions change, the sync says so: `./sync-from-vault.sh --scripts-diff` shows the
  difference, `--scripts-seen` records it as reviewed.
- The sync refuses a relay that is not whole, a relay file that holds a secret (this repo is
  public), and a work tree with uncommitted changes in the mirrored paths.

## jflow (the session structure)

`jun-harness/claude/jflow/` is built into `dist/` and linked as `~/.claude/jflow` with
everything else, but it stays off: its hooks, the delivery tick and the status line do
nothing until `~/.config/jflow/config.json` exists. `setup.sh` never makes that link.

- The config this repo links is its own: `mac-harness/claude/jflow/config.mac.json`, a copy of
  the mirrored `jun-harness/claude/jflow/config.json`, kept by hand, without the GPT keys
  (`codex_bin`, `gpt_root`, `gpt_session`, `gpt_models`, `slots.gpt`). No GPT review runs on
  this machine: each one fails before it starts and the flow table turns it into a Claude
  review (normal risk), or decides the request on the Claude review alone (high risk).
- The two files are compared by name only. `tests/test_build_link.sh` fails while they differ
  in their keys, role names or slot names (the GPT keys aside); a changed value is not
  detected, but a sync that changes the mirrored config says so.
- The `web` role writes to `~/ai-vault`, as on the server. Here that is a link made by hand
  to the vault folder (`ln -s <vault> ~/ai-vault`), so the vault's name stays out of this repo.
- Section 4 of the mirrored `jun-harness/claude/jflow/README.md` describes another repo's
  `link.sh` (`--jflow-gpt-rv`, the `<home>` shorthand, `config.json.off`) and a
  `tools/jflow_rollback.sh` that is not here. On and off in this repo are the lines below.
- On (after `./setup.sh --apply`; the first line changes nothing):

  ```
  ./link.sh --check --jflow-config ~/.config/jflow/config.json
  ./link.sh --allow-real-home --jflow-config ~/.config/jflow/config.json
  ```

  plus the crontab line of `jun-harness/claude/jflow/README.md` (section 3), installed by hand.
- Off: remove the crontab line and the link `~/.config/jflow/config.json`.
- Not ready on macOS yet (a fix here would be two more kept files): `proc_alive` in
  `jflow/bin/deliver.py` and `_is_await` in `jflow/bin/jflow` read `/proc`, so on macOS every
  process counts as gone. A session may then be resumed while it still runs, a finished review
  session is never stopped, and a second `jflow await` does not replace the first. Try jflow
  with `JFLOW_CONFIG` set to a test config before the link is made.

## making-slides on macOS

The skill reads its tools from `~/.config/making-slides/config.yaml`, so the mirrored files
name no machine path. What a Mac needs, once:

```
brew install --cask libreoffice drawio font-d2coding
brew upgrade fontconfig          # 2.18.0 answers every fc-match with the same font
uv venv ~/venvs/slides --python 3.12
uv pip install --python ~/venvs/slides/bin/python python-pptx cairosvg lxml Pillow PyYAML fonttools pytest
npm install --prefix ~/.local/share/making-slides @mermaid-js/mermaid-cli @marp-team/marp-cli
S=jun-skills/making-slides
~/venvs/slides/bin/python $S/scripts/cfg.py --save python=~/venvs/slides/bin/python \
  slides_root=~/slides 'official_pptx_glob=~/.claude/skills/synced/*/pptx' \
  tools.soffice=/Applications/LibreOffice.app/Contents/MacOS/soffice \
  tools.drawio=/Applications/draw.io.app/Contents/MacOS/draw.io \
  'tools.chrome=/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' \
  tools.mmdc=~/.local/share/making-slides/node_modules/.bin/mmdc \
  tools.marp=~/.local/share/making-slides/node_modules/.bin/marp
mkdir -p ~/.cache/making-slides/lo-profile/user/fonts
ln -s /System/Library/Fonts/AppleSDGothicNeo.ttc ~/.cache/making-slides/lo-profile/user/fonts/
python3 $S/scripts/cfg.py --check python slides_root tools.soffice tools.drawio official_pptx_glob
```

- Headless LibreOffice on macOS sees only its own fonts and those in its profile's
  `user/fonts/`: without the link above a render drops every Hangul glyph. Link each font a
  template uses into that folder as well.
- Two scripts are kept files (see above): `scripts/render_figure.py` (draw.io runs under
  `xvfb-run` on Linux only) and `scripts/text_figure.py` (finds D2Coding in `~/Library/Fonts`
  and reads a `.ttc`).
- Renders for review go through LibreOffice's plain conversion here: macOS does not let the
  Python inside LibreOffice.app run outside the app, so `render_deck.sh` skips the export that
  turns off the space LibreOffice adds between Hangul and Latin. That gap is in the review
  images only, not in the `.pptx`.
- The skill's own tests: `~/venvs/slides/bin/python -m pytest -p no:cacheprovider $S/tests`.

## Tests

```
tests/test_build_link.sh    # merge.py + link.sh
tests/test_setup.sh         # setup.sh + sync-from-vault.sh
shellcheck -x -S style setup.sh sync-from-vault.sh link.sh tests/*.sh
```
