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
- Local folders: a folder under `jun-harness/` named in `harness-local.list` (now `jverify`;
  `jreview` until it moved to `skill/` and `harness/jreview/`) is this repo's own. It is not built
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

## New layout (being migrated)

The repository is moving to a layout by feature (`harness/restructure/docs/spec.md`). The
new folders and scripts exist next to the old ones; this machine still runs on `setup.sh`
and the old `dist/` until the switch (restructure pull request 3). Nothing below is used for
`~/.claude` yet.

- `harness/<feature>/`: one harness feature. Installed parts: `agents/`, `hooks/`, `rules/`,
  `files/` (placed at `~/.claude/<path>`), a `settings.json` fragment, an `AGENTS.md`
  fragment. Not installed: `docs/`, `tests/`, `README.md`. `harness/core` holds the global
  settings (copied from `jun-harness/`, without the jflow parts). `harness/jflow` holds jflow
  (copied from `jun-harness/claude/`; per-machine config in `harness/jflow/README.md`).
- `skill/<name>/`: one skill, linked as a whole. The four `making-slides` sub-skills are
  siblings now and find the parent's scripts at its installed path.
- jreview was moved, not copied (pull request 2): its five skills are `skill/jreview*`, its
  documents and tests `harness/jreview/` (`harness/jreview/README.md`). It has no old-layout
  copy and no own `install.sh` any more: install it with `scripts/install.sh`, or link
  `~/.claude/skills/<name>` to `skill/<name>` by hand until the switch.
- Every feature has a two-line `feature.toml`: `description` and `requires`.
- `upstream/`: B's outbox towards A (`upstream/README.md` gives the form).

### Install

A machine names its features in `~/.config/jero-to-n/features.list`
(`cp scripts/features.list.example ~/.config/jero-to-n/features.list`, then edit).
`scripts/install.sh` builds `dist/` from the list (links into the feature folders plus the
merged `settings.json` and the joined `AGENTS.md`, with `CLAUDE.md` a link to it) and links
the config folder to it, one link per entry. The dry run is the default. Try it on a test
home:

```
T=$(mktemp -d)
scripts/install.sh --list scripts/features.list.example --dist "$T/dist" --link "$T/h/.claude"
scripts/install.sh --apply --list scripts/features.list.example --dist "$T/dist" --link "$T/h/.claude"
scripts/install.sh --check --list scripts/features.list.example --dist "$T/dist" --link "$T/h/.claude"
```

`--prune` removes the links of features that left the list (only links the script made,
recorded in `dist/LINKS`). Values that differ per machine (such as `model`) are not decided
by the install: pass a JSON file with `--machine-settings FILE`; it is merged last, over the
fragments. There is no built-in path; without the option, or with a FILE that does not
exist, nothing is merged.

### Sync

- A to B: A writes the changed feature folders, `outbox.list` (a hash per file) and
  `CHANGES.md` into the vault folder C. `scripts/receive.sh --from C` shows what would be
  added, changed or deleted; `--apply` writes it into the work tree (nothing is committed),
  then run `scripts/install.sh --apply`. A feature changed on both sides stops the run;
  `--take <f>` or `--keep <f>` decides it.
- B to A: `scripts/offer.sh <kind>/<name>` puts a copy and a change note into `upstream/`;
  A reads it with git. `scripts/offer.sh --clear <kind>/<name>` removes the entry once A has
  taken it; `scripts/offer.sh --check` fails while a note says TODO or a copy is stale.
- Known gap: when B deletes a feature, nothing tells A. There is no delete note in
  `upstream/`.

### Tests

`scripts/test.sh` runs everything: shellcheck, the secret scan, `tests/test_tools.py`, the
install, receive and offer tests, the migration test, the old tests, and each feature's
`tests/run.sh`. `scripts/test.sh --only scripts` skips the feature tests.
