# jun-skills

Personal Claude Code skills. The source of truth is this folder; each skill is linked into the
Claude Code skills folder (`~/.claude/skills/<name>`), so Claude Code finds it. This folder holds
general, shareable skills only; company-specific skills live elsewhere and are not synced.

## Working rules
- Edit only here. The vault copy (`1_jero_to_n/jun-skills/` in the vault by default) is written
  by the repo's `update.sh` (last step, through `tools/vault_sync.sh`): it mirrors the files git
  would commit in this folder (rsync --delete, only inside that copy)
  after a forbidden-word check on exactly those files. The word list is not kept in this repo;
  no list → the sync is refused. `tests/test_portable.py` reads the making-slides word list
  (`MAKING_SLIDES_FORBIDDEN_TERMS`, or `forbidden-terms.txt` in `MAKING_SLIDES_CONFIG_DIR`,
  default `~/.config/making-slides/`) and skips the word test without it.
- Adding a skill: create the folder, add a line to the repo's `skills.list`, update this README,
  then run `./update.sh --dry-run` from the repo root.

---

## making-slides (slide bundle)

### Skills
| Skill | What it does | When | Call alone |
|---|---|---|---|
| `making-slides` (top) | Runs a deck end to end: settings → outline → sample → figures → build → review → finish, with human checkpoints H1–H4 and review rounds | "make / revise / fill slides" on any template profile or reference pptx | yes: `/making-slides` |
| `outlining-talks` | Outline and deck.yaml entries, one message per slide, evidence with conditions | first stage, or choosing content for given slides | through the top skill |
| `building-decks` | Template mode (clone a template profile's sample slides, fill placeholders) and reference mode (edit only named slides in the reference's format) | whenever deck.yaml becomes a pptx | through the top skill |
| `drawing-diagrams` | draw.io / Mermaid / SVG figures at slot size, requirements and key elements in `<id>.fig.yaml`, SVG + PNG | new figure or "change this figure" | yes: `/drawing-diagrams` |
| `reviewing-slides` | lint + official validate + render + fresh-eyes visual review + source check + metrics | after any build, or "is this deck good?" | yes: `/reviewing-slides` |

### Hierarchy
```
<company skill, optional: passes its template profile and rules>
└── making-slides
    ├── outlining-talks
    ├── building-decks
    ├── drawing-diagrams        (also standalone)
    └── reviewing-slides        (also standalone)
```

### Folder
```
making-slides/
├── SKILL.md              top skill: settings, stages, version folders, checkpoints, review rounds
├── config.example.yaml   all settings with examples (copy to ~/.config/making-slides/config.yaml)
├── slidekit/             Python: config (lookup order), fill (reference mode), template_build, images, drawio
├── scripts/              CLIs: cfg, build_deck, fill_slides, make_sample_profile, profile_reference,
│                         render_figure, check_figure, lint_pptx, render_deck.sh (+ lo_export_pdf),
│                         import_marp, spec_to_marp, normalize_svg, text_figure, edit_count
├── tests/                pytest on a generated sample profile; portable checks (no listed forbidden words, no machine paths)
└── skills/<sub-skill>/   SKILL.md + reference/ (profile-format, visual-rubric, recurring-defects, source-check)
```

### Settings
Each value: caller's template profile (`--profile` / `MAKING_SLIDES_PROFILE`) → `MAKING_SLIDES_<KEY>`
environment → `config.yaml` or `config.md` in the user config folder (`MAKING_SLIDES_CONFIG_DIR`,
default `~/.config/making-slides/`) → tools on PATH → ask the user (or, headless, report the missing
list). `cfg.py --check` also flags a python without python-pptx, a validator glob that finds nothing,
and keys left at the built-in default. Answers are saved only after the user agrees, with
`cfg.py --save key=value …`, into the user config folder. `cfg.py --show` prints what is used and from where.

### Calls
- `/making-slides 이 내용으로 사내 발표 15장 만들어 줘` (template mode, with a profile)
- `/making-slides customer-intro.pptx 7–10쪽에 use case 넣어 줘` (reference mode)
- `/drawing-diagrams figures/routing.fig.yaml: 서버 A 화살표를 빨간 점선으로` (figure only)
- `/reviewing-slides build/x.pptx 7–10쪽`

### State
| Part | State |
|---|---|
| reference mode (clone, reorder, renumber, `--map`), figures, lint, render, visual review | built; used on a customer intro deck through five review rounds |
| template mode on a profile (`build_deck.py --profile`, `make_sample_profile.py`, `table_colors`) | built + tested on the generated sample profile |
| settings lookup (`slidekit/config.py`, `scripts/cfg.py`, config.md, PATH, missing list) | built + tested (2026-11-27) |
| interactive settings path (ask → offer to save → `cfg.py --save` → build) from an empty config folder | tried in a live session, fixed, passed (2026-11-27) |
| forbidden word list kept outside the bundle (portable test + sync guard) | built + tested (2026-11-27) |
| Marp import / export, Mermaid path, foreign SVG, text diagrams | built |
| figure checks: contrast, label_line, box_gap, box_contrast, same_size, same_span, same_style, key_* , css_color, operator_label | built + tested |
| lint: overflow, title_wrap, figure_text, changed_other with `--base`/`--map` | built + tested |
| title_wrap limits from PowerPoint wraps: error > 90 %, warning > 89 % of the title box (was 93 %) | built + tested (2026-11-27) |
| title as runs with a colored head (`title: [{text, color}, …]` in deck.yaml) | built + tested (2026-11-27) |
| `replace: [{name | text_contains, find, with}]` in reference mode: edit words inside one run, other runs keep their format | built + tested (2026-11-27) |
| human edit-count metric (`edit_count.py`) | built + tested; waiting for a human-edited deck |
| TODO: pixel check on the rendered PNG (ring brightness inside/outside each key border; greyscale and blur) | not built |

---

## pstack imports (unslop, tdd, correct, technical-writing)

Source: `https://github.com/cursor/plugins`, commit `4d5593ed`, path
`harness/pstack/claude-code/skills/<name>/`. MIT, Copyright (c) 2026 Lauren Tan; full text in
`THIRD_PARTY/pstack-LICENSE`.

### Skills
| Skill | What it does | When | Call alone |
|---|---|---|---|
| `unslop` | Removes AI-writing patterns from prose by a numbered rule list | editing any prose | yes, only as `/unslop` |
| `tdd` | Writes a failing regression test before the bug fix, with a skip rule when a test is impractical | a bug fix with a cheap test path | yes, only as `/tdd` |
| `correct` | Turns repeated agent mistakes into architecture, types, lints or tests, then a rule table | after repeated corrections in a repo | yes, only as `/correct` |
| `technical-writing` | Docs, PR and commit text standard (Diátaxis, Google style, STE, Global English) | writing or reviewing docs, PR text, commit messages | yes, only as `/technical-writing` |

All four set `disable-model-invocation: true`, so the model does not trigger them on its own.

### Local changes
- `technical-writing`: removed the Claude Code adapter line (its link target is not imported),
  the upstream-team rule on indenting code snippets with tabs, and the rule against pasting
  swarm logs, SHA lists and metric tables; added one line that limits Korean text to the rules
  that are not English grammar (skip the Global English section).
- `unslop`, `tdd`, `correct`: unchanged.
- `technical-writing` tells the session to apply `unslop`, so keep both.

### Re-import
Diff the new upstream commit's `harness/pstack/claude-code/skills/<name>/` against these folders,
copy the upstream changes, then reapply the local changes above and update the commit here.

## mattpocock import (spec-interview)

Source: `https://github.com/mattpocock/skills`, commit `bbadaa6`, paths
`skills/productivity/grilling/SKILL.md`, `skills/productivity/grill-me/SKILL.md` and
`skills/engineering/to-spec/SKILL.md`. MIT, Copyright (c) 2026 Matt Pocock; full text in
`THIRD_PARTY/mattpocock-LICENSE`.

### Skills
| Skill | What it does | When | Call alone |
|---|---|---|---|
| `spec-interview` | Interviews the user in rounds and writes a spec to `~/chief/specs/<slug>.md` (or writes it straight from the conversation with `direct`) | before planning something to build | yes, only as `/spec-interview` |

It sets `disable-model-invocation: true`: it runs a long interview and writes a file outside
the repo, so it starts only when the user asks. It calls no other skill.

### Local changes
- Merged `grilling` (interview engine), `grill-me` (entry) and `to-spec` (spec template) into
  one self-contained file.
- Dropped from `to-spec`: the issue-tracker publish and its label, `/setup-matt-pocock-skills`,
  the mandatory glossary/ADR step (kept as "follow `GLOSSARY.md`/ADRs if present"), the long
  user-story list and the separate seam-confirmation step.
- Added: a seed checklist (scope, out of scope, failure behaviour, tests, done-when), a
  remaining-decisions estimate per round, the stop / rest-as-recommended exit, a confirmation
  gate before any write, a no-overwrite write to `~/chief/specs/<slug>.md` (private `mktemp -d`
  draft, `os.link` publish with a numeric suffix), the done-when section and a language rule.

### Re-import
Diff the three upstream files at a new commit against the old commit, port the upstream
changes into `spec-interview/SKILL.md`, keep the local changes above and update the commit here
and in the source line at the end of `SKILL.md`.
