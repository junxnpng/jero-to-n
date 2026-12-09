# Restructure pull request 2: implementation notes

Date: 2026-12-06 · Branch `restructure-p2` from `origin/main` `2d28e30` (pull request 1
merged) · Plan: `plan.md` revision 2, section "Pull request 2", with the user's decisions
below, which override it · Run on macOS only: Darwin, bash 3.2.57, Python 3.9.6, shellcheck
0.11.0, pyflakes not installed. No Ubuntu run, no separate review session (the user reviews).

## Commits

| Commit | Content |
|---|---|
| `de01b9c` | `harness/jflow/` copied, `jflow_hooklib.py` lookup (choice 12), `README.md` with the per-machine config (choice 18), `tests/run.sh`; jflow part of `test_migration.sh`; `harness/jflow` in the example list |
| `83d6e47` | jreview moved (`git mv`) to `skill/jreview*` and `harness/jreview/`; old `install.sh` and its test removed; paths fixed; example list; `.gitignore` |
| `9ba94b7` | making-slides sub-skill `<bundle>` and stale paths (choice 13), tests widened; `test_migration.sh` lists the changed files; top README notes |
| `fdaf731` | offers in `upstream/`: `harness/jflow`, `skill/{making-slides,building-decks,drawing-diagrams,reviewing-slides,spec-interview}` |
| `2e54250` | `tests/test_offer.sh` counts the offers already in `upstream/` |
| (this file) | these notes |

## What was copied (jflow, plan 2.1)

From `jun-harness/claude/` (old files untouched; the old build still works,
`python3 tools/merge.py --out <tmp>` → 101 entries, `test_build_link.sh`, `test_setup.sh`
pass):

- `agents/jflow-*.md` (8) → `harness/jflow/agents/`
- `hooks/jflow_{guard,prompt,session,stop,stopfail}.py` → `harness/jflow/hooks/`, unchanged
- `hooks/jflow_hooklib.py` → `harness/jflow/hooks/`, changed: `JFLOW_DIR` = `HERE/../jflow`
  when it is a folder, else `HERE/../files/jflow`; `LIB`, `JFLOW_BIN`, `MD_FORMAT` under it
- `jflow/**` → `harness/jflow/files/jflow/**`, unchanged
- `settings.json`: the third `PreToolUse` item and the `SessionStart`, `Stop`,
  `UserPromptSubmit`, `StopFailure` arrays → `harness/jflow/settings.json`
- new: `feature.toml` (`requires = ["harness/core"]`), `README.md` (from the top README's
  jflow section and choice 18; the config command was run once and its output is `==`
  `mac-harness/claude/jflow/config.mac.json`), `tests/run.sh` (choice 29)

`mac-harness/` and the kept files stay until pull request 3 (plan section 8).

## What was moved (jreview; replaces plan 2.2 and choice 14)

Plan 2.2 and choice 14 describe the single-skill v1 layout (`roles/`, `references/`,
`~/.claude/jreview/`), which is outdated: jreview is now five self-contained skills. User
decision: move, not copy; no `files/` part, nothing under `~/.claude/jreview`.

| Old (`jun-harness/jreview/`) | New |
|---|---|
| `skills/<name>/` (jreview, jreview-find, jreview-intent, jreview-sources, jreview-verify) | `skill/<name>/` + `feature.toml` |
| `README.md` | `harness/jreview/README.md` (paths, install, tests updated) |
| `*.md` (spec, plans, reviews, impl notes) and `v1/` | `harness/jreview/docs/` (text unchanged but `plan-skills.md`'s note) |
| `tests/` without `test_install.sh` | `harness/jreview/tests/` |
| `install.sh`, `tests/test_install.sh` | removed |

`requires`: `skill/jreview` names its four sub-skills; each sub-skill names `skill/jreview`
(as the making-slides sub-skills name `skill/making-slides`). `harness/jreview` requires
nothing and installs nothing. No `feature.toml` names `jverify-grade`: it stays in
`jun-harness/jverify/` (another session owns jverify); the README says how it is installed.

Changed in the move, only where a path broke:

- `tests/run.sh`: `ROOT`/`SKILLS` (= `<repo>/skill`) in place of `$SRC/skills`; `jverify-*`
  from `<repo>/jun-harness/jverify/skills/`; shellcheck list without `install.sh` and
  `test_install.sh`, with `fake-codex/codex`; the install-test call removed; the "installed
  elsewhere" hint names features.list. `unit` now exits 77 (skipped) when pytest is missing
  and nothing else failed, so `scripts/test.sh` does not count it as a pass.
- `tests/make_scratch.sh`: settings source `harness/jreview/docs/v1/settings.yaml`.
- `tests/test_*.py`: `ROOT` = repository, skills under `ROOT/skill`; the identity checks of
  the four `read_settings.py` and two `start_run.py` copies are unchanged otherwise.
- `skill/jreview/SKILL.md`: the three "install.sh --apply ..." hints (the script is gone)
  now name the features.list lines. No other skill file changed.
- `.gitignore`: `/harness/jreview/tests/runs/` added; the old line kept so older run logs in
  a checkout stay ignored.
- `docs/plan-skills.md`: a note at the top that the paths moved.

`scripts/test.sh` needed no change: its feature loop runs `harness/jreview/tests/run.sh`
without an argument, which is `unit`. The behaviour kinds are never run from it.

## making-slides sub-skills (plan 2.3)

As choice 13, path problems only: `<bundle>` in `building-decks`, `drawing-diagrams`,
`reviewing-slides` is `${CLAUDE_CONFIG_DIR:-~/.claude}/skills/making-slides`;
`<bundle>/scripts/make_sample_profile.py` in `building-decks/SKILL.md` and
`reference/profile-format.md`; `skills/building-decks/...` in `build_deck.py`,
`make_sample_profile.py`, `slidekit/config.py`; `spec-interview/SKILL.md` license line.
`test_skill_meta.py` and `test_portable.py` cover the four sibling folders (46 files scanned,
4 more frontmatter cases, all pass). `test_frontmatter[making-slides]` stays a known failure.

## Offers (plan 2.4)

`scripts/offer.sh` with a note each (notes written from the changes above, no TODO):
`harness/jflow`, `skill/making-slides`, `skill/building-decks`, `skill/drawing-diagrams`,
`skill/reviewing-slides`, `skill/spec-interview`; all `base: none`. `offer.sh --check` → `ok
(6 offered)`. `tests/test_offer.sh` copied these offers into its temp repo and expected
`ok (1 offered)`; it now counts them first.

## Not done

- **jverify (plan 2.5)**: skipped by user decision. `jun-harness/jverify/` and the untracked
  `verification/` are untouched (`git diff 2d28e30 HEAD -- jun-harness/jverify` empty).
  `jun-mods/` is not in git and not in this worktree; nothing to remove.
- Ubuntu run, fresh review session (user decision).
- Two empty folders `jun-harness/jreview/{,skills/}` were left in this worktree after the
  `git mv` (`rmdir` was refused by the permission system; git does not track them).

## Commands and results

| Command | Result |
|---|---|
| `bash scripts/test.sh` | exit 0; `test: 14 passed, 0 failed, 1 skipped, 1 known failure(s) (system mac)` (skipped: pyflakes; known: `test_frontmatter[making-slides]`) |
| `bash harness/jreview/tests/run.sh unit` | `shellcheck: 0 findings`, `311 passed` |
| same with a `python3` that has no pytest | exit 77 |
| `bash tests/test_migration.sh` | `41 passed` |
| `bash harness/jflow/tests/run.sh` | 5 ok; with the unchanged `jflow_hooklib.py` the lookup check fails (`LIB is no folder: .../harness/jflow/jflow/lib`), tried once, restored |
| `bash scripts/test.sh --only harness/jflow` | exit 0 |
| core + jflow fragments merged (`settings_merge.merge_fragments`) vs `jun-harness/claude/settings.json` | `==` and same `json.dumps` (key order) |
| `grep -rnE 'this dir>/\.\./\.\.\|skills/building-decks\|`scripts/make_sample\|THIRD_PARTY' skill/` | no output |
| `bash skill/making-slides/tests/run.sh` | `35 passed, 1 skipped, 1 deselected` + the known failure |
| Trial: `L="--list scripts/features.list.example --dist $T/dist --link $T/h/.claude"`, `T` under the scratchpad | |
| `scripts/install.sh --dry-run --apply $L` | exit 0 |
| `scripts/install.sh --apply $L` | exit 0, `install: done` |
| `scripts/install.sh --check $L` | exit 0, `check: ok (18 feature(s), ...)` |
| in `$T/h/.claude`: `skills/jreview-{find,intent}/bin/start_run.py`, `skills/jreview-verify/bin/check_findings.py`, `skills/jreview-sources/bin/sources.py`, `skills/jreview/SKILL.md`, `jflow/bin/jflow`, `hooks/jflow_hooklib.py`, `agents/jflow-chief.md`, `CLAUDE.md` | all resolve |
| `$T/h/.claude/settings.json` vs `jun-harness/claude/settings.json` | `==` |
| `HOOKS=$T/h/.claude/hooks bash harness/jflow/tests/run.sh`, same for core | pass |
| `B=$T/h/.claude/skills/making-slides; test -x $B/scripts/render_deck.sh && python3 $B/scripts/cfg.py --check python` | exit 0 |
| `JREVIEW_PROJECT_ONLY=1 bash harness/jreview/tests/run.sh find` | exit 0: on `bug` the planted median defect found as C1, on `clean` 0 candidates; both `find.md` read whole from `skill/jreview-find/`; cost about $0.34 (0.171 + 0.167 USD); logs in `harness/jreview/tests/runs/find/20261206T143339Z/` (ignored) |
| `shellcheck -x -S style` on every changed shell script | no output |
| `python3 tools/secretscan.py` over every file added or changed against `2d28e30` | exit 0 |

## After merge, on this Mac

`~/.claude/skills/jreview`, `jreview-find`, `jreview-intent`, `jreview-verify` are links into
`<repo>/jun-harness/jreview/skills/<name>`, which no longer exists after the merge is pulled.
Until the switch (pull request 3) relink them by hand to `<repo>/skill/<name>`
(`<repo>` = `/Users/jun/Documents/jero-to-n`); `jreview-sources` is not linked today and can
be added the same way. After the switch they are made by `scripts/install.sh --link`.

## Open points

- `jverify-grade` is outside the new layout, so `skill/jreview` cannot require it; the
  `jreview` and `sources` behaviour runs use `jun-harness/jverify/skills/jverify-grade`.
- The jreview history documents in `harness/jreview/docs/` still name the old paths (kept as
  written; `plan-skills.md` and the README say so).
- The comment in the four `read_settings.py` copies names `tests/test_read_settings.py`
  (now `harness/jreview/tests/`); left as is, the copies must stay identical.
- `harness-local.list` still names `jreview`; harmless (a missing local folder is ignored),
  removed with the list in pull request 3.
