# Skills

[한국어](README.ko.md)

The originals of my skills, one folder each. When to use which one, and when to make a new one, is in
[docs/skills](../docs/skills.md). A tool gets a link to the folder, not a copy, so that a change here holds everywhere.

## What is here

"By name" means that only the user starts it, such as `/tdd`. The others a model may also start.

| Skill | What it does | By name |
|---|---|---|
| `spec-interview` | Asks in rounds, each question with a recommended answer, and writes a spec to `~/chief/specs/` | yes |
| `web-research` | One agent reads primary sources and leaves a file with a source for every claim | |
| `writing-doc` | Writes, revises or reviews an English technical document with the next two | |
| `technical-writing` | The standard for sentences and structure | |
| `unslop` | Takes the habits of AI writing out of a text, by numbered rules | |
| `making-slides` | A PowerPoint deck from outline to review, with the next four. Settings: its [README](making-slides/README.md) | |
| `outlining-talks` | The outline, one message per slide | |
| `building-decks` | Fills a template or named slides of a given deck | |
| `drawing-diagrams` | Figures as draw.io, Mermaid or SVG, with checks | |
| `reviewing-slides` | Checks and renders a deck, and lists its defects | |
| `tdd` | A failing test first, then the fix of the bug | yes |
| `correct` | Turns a repeated mistake into a type, a lint rule or a test | yes |
| `jreview` | One review of a branch, with the next four and `jverify-grade` | |
| `jreview-find` | Suspected defects that the branch adds | |
| `jreview-intent` | Each acceptance criterion against the code | |
| `jreview-sources` | The tool's own reviewers and Codex as further sources. Codex is an outside service and runs only with permission | |
| `jreview-verify` | An independent check of each suspicion, and the report | |
| `jverify-run` | All the checks below that a committed Go change needs, with one verdict | |
| `jverify-basics` | Checking by hand where the scripts do not fit, such as code that is not Go | |
| `jverify-grade` | How risky the change is, and which checks to run | |
| `jverify-intake` | Tests deleted, skipped or weakened, settings relaxed, new dependencies | |
| `jverify-static` | Build, vet, linters, known vulnerabilities and secrets: only what the change adds | |
| `jverify-tests` | The tests of the changed packages, before and after | |
| `jverify-mutation` | Whether the tests of the change can fail at all | |
| `jverify-review` | A test that reproduces each finding of `jreview` | |
| `jverify-acceptance` | Acceptance tests written and locked by an agent that does not build | |

- A skill that uses others finds them beside itself. Link those together.
- `testkit/` (a small Go project with planted faults) and `tests/` are for the tests. They are no skills: do not link them.

## What they need

- **Claude Code:** `jreview` and all `jreview-*` call its skills, agents and built-in reviewers by name. In another tool, leave
  them out and get the review of [docs/review](../docs/review.md) alone. `jverify-review`, `jverify-acceptance`,
  `making-slides`, `reviewing-slides`, `writing-doc` and `web-research` name its way of starting an agent, loading a skill or
  asking. In another tool, do that step in the tool's own way.
- **Codex CLI:** optional, for `jreview-sources`. It sends the change out, so it runs only when the user allowed that for the
  job.
- **`jverify-*`:** git and Python 3.9 or newer, for `jverify-grade`, `jverify-intake` and `jverify-acceptance` 3.11 or
  newer. The checks use Go, staticcheck, govulncheck, gitleaks and gremlins; a missing one gives `unknown`, not a pass.
  Code that is not Go goes to a person. The texts call the scripts under `~/.claude/skills/`; for another tool, use the
  path of the linked folder.
- **Slides:** the table in the [README of making-slides](making-slides/README.md), which also says what
  `making-slides/scripts/cfg.py --check` finds. The review of a deck, and work from a given deck, need the official `pptx`
  skill of Anthropic.

What they leave behind in the repository they check: `jreview` makes `.jreview/` and a line for it in `.git/info/exclude`, and
`jverify-*` make `.git/jverify/`. Both make worktrees of their own in between and remove them.

## Tests

```bash
bash skills/tests/run.sh                  # everything, side by side, about a minute
bash skills/tests/run.sh jreview intake   # only suites with these words in the name
```

This calls no model. `skills/jreview/tests/run.sh find` and its other kinds do, and use up the plan's limit. The other skills
are text only: apart from their form, only use shows whether they work. The search for company words in the slide skills runs
only where a list of them is at `~/.config/making-slides/forbidden-terms.txt` or in `MAKING_SLIDES_FORBIDDEN_TERMS`; otherwise
the output says that it was skipped.

## Where they come from

| Skill | Source | Changed here |
|---|---|---|
| `tdd`, `correct` | [cursor/plugins](https://github.com/cursor/plugins) at `4d5593ed`, `harness/pstack/claude-code/skills/`, MIT | nothing |
| `technical-writing` | the same | Left out: the line on a Claude Code adapter, indenting with tabs, the rule on swarm logs. Added: a line on Korean. New description, and `writing-doc` can load it |
| `unslop` | the same | New description, and `writing-doc` can load it |
| `spec-interview` | [mattpocock/skills](https://github.com/mattpocock/skills) at `bbadaa6`, `grilling`, `grill-me` and `to-spec`, MIT | Merged into one, without the issue tracker. Added: what every spec must settle, a yes before writing, no overwriting |
| `web-research` | the same at `9d775f4`, `research`, MIT | Added: counter-evidence, type and date of a source, conditions of numbers, gaps, a second look at the main claims |
| The others | my own. One rule of `writing-doc` takes up an idea of `writing-shape` in mattpocock/skills | |

- The licence lies in the folder of each skill that was taken over.
- To take over a newer version, compare the two versions at the source, bring over what changed, keep the changes named here,
  and put the new commit into this table.
- Plans and reviews from when they were built are on the branch `main-before-concept`.
