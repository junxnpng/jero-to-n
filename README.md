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
jun-harness/          AGENTS.md and claude/: settings.json, agents, hooks, rules, status line, ws
jun-skills/           skills (see jun-skills/README.md)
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
  them here: the next sync replaces them.
- Local folders: a folder under `jun-harness/` named in `harness-local.list` (now `jreview`
  and `jverify`: specs and plans of tools not built yet) is this repo's own. It is not built
  into `dist/` and a sync neither writes nor deletes it, committed or not. Any other new
  folder under `jun-harness/` still stops the build.
- Not mirrored: `link.sh` and `tools/`. This repo keeps its own versions, which also run on
  macOS (bash 3.2, BSD find, no getent, case-insensitive file system, `.DS_Store`). When the
  relay's versions change, the sync says so: `./sync-from-vault.sh --scripts-diff` shows the
  difference, `--scripts-seen` records it as reviewed.
- The sync refuses a relay that is not whole, a relay file that holds a secret (this repo is
  public), and a work tree with uncommitted changes in the mirrored paths.

## Tests

```
tests/test_build_link.sh    # merge.py + link.sh
tests/test_setup.sh         # setup.sh + sync-from-vault.sh
shellcheck -x -S style setup.sh sync-from-vault.sh link.sh tests/*.sh
```
