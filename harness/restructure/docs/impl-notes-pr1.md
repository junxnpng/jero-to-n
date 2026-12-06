# Restructure pull request 1: implementation notes

Date: 2026-12-06 · Branch `restructure-p1` from `e4b631f` (`origin/main` `ca1a56c` plus the
local vault-sync commits merged) · Plan: `plan.md` revision 2 with `plan-review.md` and
`plan-review-2.md` (copies in this folder) · Run on macOS only: Darwin, bash 3.2.57,
Python 3.9.6, shellcheck 0.11.0, pyflakes not installed. Ubuntu was not available.

This is the second implementation of pull request 1. The first is on the local branch
`restructure-1` (commits `4fd5ce5..2dc4a7a` on the older base `6f1b77e`); it was implemented,
reviewed by a separate session, and its review findings were fixed there. This run reuses
its scripts, tools and tests and redoes the content copies on the current base.

## What was reused from `restructure-1`

Cherry-picked, in the same order and with the same messages:

| Commit here | From | Content |
|---|---|---|
| `49699d5` | `4fd5ce5` | `upstream/{README.md,BASES}`, `.gitignore` (`/research/`, `/dist.next/`), `harness/restructure/{feature.toml,docs/}` with copies of `spec.md`, `plan.md`, `plan-review.md`, `plan-review-2.md` |
| `29ea837` | `1d23106` | `harness/core/` (recopied and checked, see below) |
| `9ef9c33` | `20e702d` | `skill/` (recopied and checked, see below) |
| `7868c8c` | `ee6ee4c` | `tools/{features,settings_merge,treehash,outbox,secretscan,snapshot}.py`, `tests/{lib.sh,test_tools.py}` |
| `62be21b` | `2135cfd` | `scripts/install.sh`, `scripts/features.list.example`, `tools/installer.py`, `tests/test_install.sh` |
| `630abf1` | `1c12dac` | `scripts/receive.sh`, `tools/syncer.py`, `tests/test_receive.sh` |
| `60a3e91` | `49123bd` | `scripts/offer.sh`, `tests/test_offer.sh` |
| `4fed68f` | `9b08950` | `scripts/test.sh`, `harness/core/tests/run.sh`, `skill/making-slides/tests/run.sh`, `tests/test_migration.sh` |
| `1e96bb6` | `9bd12f7` without `probe_links.sh` | README section "New layout (being migrated)" |
| `b11435d` | `c3de8ca` | the review fixes in receive and install |

One conflict: `.gitignore`, where the current base added `/jun-harness/jreview/tests/runs/`.
Both blocks were kept. Not taken: `2dc4a7a` (`probe.md` and the old notes; these notes
replace them) and `harness/restructure/tests/probe_links.sh`.

The four documents in `harness/restructure/docs/` were compared with
`docs/restructure/*.md` of the main checkout: byte-identical.

## What was recopied from the current base

`git diff --stat 6f1b77e e4b631f` outside `jun-harness/jreview` and `jun-harness/jverify`
changes only `.gitignore`: the sources of `harness/core` and `skill/` did not change between
the two bases. They were still copied again from the current tree, with a scratch script
(`git ls-files` of each source, `shutil.copy2`):

- `harness/core/`: `jun-harness/AGENTS.md`, `hooks/{secret_guard,git_push_guard}.py`,
  `rules/scripts.md`, `files/{statusline-command.sh,statusline.conf,ccusage-cache.sh}`; the
  `settings.json` split of choice 3 computed from `jun-harness/claude/settings.json` and
  compared `==` with `harness/core/settings.json`. No jflow part.
- `skill/`: what `skills.list` and `jun-skills/` hold now, the same ten skills:
  `making-slides` (without `skills/`), `outlining-talks`, `drawing-diagrams`,
  `building-decks`, `reviewing-slides` at top level, and `correct`, `spec-interview`, `tdd`,
  `technical-writing`, `unslop`; `LICENSE` from `jun-skills/THIRD_PARTY/` for the five
  imports. Text unchanged.

Result: `git status --short` empty after the copy, so the cherry-picked copies equal the
current sources. `tests/test_migration.sh` compares against the current old-layout folders
in the work tree, so it needed no change; it passes (24 cases) and fails when one line is
appended to `skill/tdd/SKILL.md` (tried once, then restored with `git checkout`).

jreview and jverify are not copied or moved: jreview moves in pull request 2,
`jun-harness/jverify` stays where it is through the restructure.

## Departures from the plan

- **Step 1.0, the probe, is dropped** (user decision). No `probe_links.sh`, no `probe.md`.
  The manual check in `spec.md` ("Checked on 2026-12-06": Claude Code reads a skill as a
  real folder with a symlinked `SKILL.md`, as a symlinked folder, and as a plain folder; the
  user-level skills on this Mac are already folder symlinks into `dist/`) stands in for it.
  The spec's open question stays open: a link to a link (config folder to `dist/` to the
  feature folder), `CLAUDE.md` as a link, and rules and agents through two links were not
  tried. Nothing in this pull request depends on it, since no real config folder is linked.
- **Known failure instead of a failing run** (user decision). `test_skill_meta.py::
  test_frontmatter[making-slides]` fails on the skill's own text (the description has "Use
  to"; the test wants "Use when/whenever/after/at"). It fails the same way on `main` in
  `jun-skills/making-slides`. The skill text is left unchanged (it comes from the company
  repo). `skill/making-slides/tests/run.sh` holds a `KNOWN` list (pytest node id and
  reason): it deselects those tests from the main run, runs each on its own, prints
  `known failure: <id> (<reason>)` while it fails, and fails the run if a listed test passes
  again or does not run. `scripts/test.sh` prints each `known failure:` line under its step,
  counts them in the summary line and lists them at the end. Checked: in a scratch copy with
  a passing test put in `KNOWN`, run.sh printed `FAIL known failure now passes` and did not
  exit 0.
- All departures listed in the notes of `restructure-1` still hold, since the same code is
  used: `--machine-settings FILE`, `--check` checking the default link folder unless
  `--no-link`, `tools/distctl.py` unchanged (review N-M10), receive and offer both in
  `tools/syncer.py`, `scripts/features.list.example` present in this pull request (core and
  the ten skills), `link update:` for a recorded link with an old target. The full list is in
  `git show restructure-1:harness/restructure/docs/impl-notes-pr1.md`.

The old layout (`setup.sh`, `link.sh`, `sync-from-vault.sh`, `jun-harness/`, `jun-skills/`,
`mac-harness/`, `skills.list`, `harness-local.list`, `tools/{merge,layers,localdirs,distctl,
srcfiles}.py`, `tests/test_build_link.sh`, `tests/test_setup.sh`) is untouched:
`git diff --stat e4b631f HEAD -- <those paths>` is empty.

## Commands run and results

| Command | Result |
|---|---|
| `bash scripts/test.sh` | exit 0; `test: 12 passed, 0 failed, 1 skipped, 1 known failure(s) (system mac)` (skipped: pyflakes not installed; known: the making-slides test above) |
| `python3 -m unittest tests/test_tools.py` | `Ran 21 tests ... OK` |
| `bash tests/test_install.sh` | `tests: 45 passed, 0 failed, 0 skipped` |
| `bash tests/test_receive.sh` | `tests: 30 passed, 0 failed, 0 skipped` |
| `bash tests/test_offer.sh` | `tests: 15 passed, 0 failed, 0 skipped` |
| `bash tests/test_migration.sh` | `tests: 24 passed, 0 failed, 0 skipped` |
| `bash tests/test_build_link.sh`, `bash tests/test_setup.sh` (old) | 35 passed, 38 passed |
| `bash harness/core/tests/run.sh` (inside `scripts/test.sh`) | ok |
| `bash skill/making-slides/tests/run.sh` | exit 0; `31 passed, 1 skipped, 1 deselected`, then the `known failure:` line |
| `shellcheck -x -S style scripts/*.sh tests/*.sh harness/*/tests/*.sh skill/*/tests/*.sh` | no output |
| Trial, `T` a scratch folder, `L` = `--list scripts/features.list.example --dist $T/dist --link $T/h/.claude` | |
| `scripts/install.sh $L` (no action) | exit 1: `stop: $T/dist does not match the list` / `next: run scripts/install.sh --apply first`; nothing written (as choice 19: `--link` alone needs a matching `dist/`) |
| `scripts/install.sh --dry-run --apply $L` | exit 0, `install: dry run; nothing changed` |
| `scripts/install.sh --apply $L` | exit 0, `install: done`; 9 entries and 10 skill links in `$T/h/.claude` |
| `scripts/install.sh --check $L` | exit 0, `check: ok (11 feature(s), links in $T/h/.claude)` |
| `scripts/install.sh --apply $L` again | `install: nothing to do`, exit 0 |
| `python3 tools/secretscan.py <every file added or changed against e4b631f>` and over `harness skill upstream scripts tools tests README.md .gitignore` | exit 0, nothing found |

## Open points

- Ubuntu run (step 1.12) not done: no server here. Every result above is macOS only.
- A fresh review of this run (step 1.13): the code is the reviewed code of `restructure-1`;
  the new parts are the recopy (no diff), the known-failure listing and these notes.
- The documents in `harness/restructure/docs/` (copies, text unchanged) hold the local home
  path in a few evidence lines (`plan.md:32`, `plan-review.md:40,161`,
  `plan-review-2.md:64,72,136,158`). Not a secret, and the repository already has such lines
  in `jun-harness/jreview/`; say if they should be cut before the push, since the repository
  is public.
- From `restructure-1`, still open: whether `--machine-settings` should be remembered in
  `dist/`; where the copy of a tool-changed `settings.json` goes when `--list` is inside the
  repository; the link-to-a-link question of the spec.
- `test_skill_meta.py` globs `skills/*/SKILL.md`; after flattening it checks only
  `making-slides` itself. Choice 13 (pull request 2) widens it to the four sibling folders.
- Scratch folders left: `/private/tmp/claude-501/s/949965431059/scratchpad/p1work/`
  (recopy script, trial install, scratch copy of making-slides).
