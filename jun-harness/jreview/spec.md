# Code review system design (md-based, in the harness)

Date: 2026-12-05 · Source: interview · Status: fixed by the user on 2026-12-05

Replaces `code-review-system-design.md`. That spec put the stage logic in a script; the user
wants a review system that lives in the LLM harness as md files, with the skills and programs
it needs installed and used rather than written by us.

Inputs read for this spec: the verification design
(`jero-to-n/jun-harness/jverify/design.md`, built on
`chief/specs/agent-code-verification-architecture.md`), the review research report
(`jero-to-n/reports/jreview/코드 리뷰 시스템 제반지식.md` and its summary), the earlier notes
`jero-to-n/reports/jreview/summary-1-review-flow.md`, and the jflow review role and rules.

## Problem

Code changes written by agents need a review that catches what machines cannot settle: whether
the change does what was asked, and whether it adds a behaviour or security defect. The
verification tool (`verify`, designed but not built) already settles build, lint, types, test
runs and test strength by machine. A review system that repeats those checks wastes budget and
produces two answers to one question. No review system exists today that is built around that
split, that runs on either Claude or Codex, and that uses the review skills and tools the
vendors already ship.

## Solution

A review system made of md files inside the LLM harness. The user calls one skill on a diff.
The main session reads the skill and runs the stages; three role files (find, intent check,
verify) each run as a new subagent. Skills and programs that already exist are installed and
used as parts. The result is `findings.json` (the layer-7 format of the verification design)
plus a readable report. The system reports and never blocks.

## Decisions

Form

- The system is a set of md files: one skill (`SKILL.md`: stage order and rules), three role
  files (find, intent check, verify; each run as a new subagent), reference files (severity
  criteria, output format, default review rules), and a template for the per-repository
  `REVIEW.md`.
- The main session that read the skill runs the stages. There is no orchestrating script.
- The only code we write is a format checker for `findings.json`. Deduplication, the cap and
  the tier decision are rules in the skill md. How much they vary between runs is watched with
  the evaluation set.
- Claude Code first. The prompt bodies (find, intent check, verify) are shared md files that
  are not tied to a harness; the Codex version adds only a thin entry file.
- Location: the personal settings repository (`jun-harness`). Nothing goes into a project
  repository's `.claude/`, `.codex/` or `AGENTS.md`.
- Deliverable: the md files themselves and a short explanatory document. The evaluation set is
  described (how to build it, how to score); collecting it is the next piece of work.

Installed parts

- Default parts: Claude's built-in `code-review` skill; the Codex CLI (`codex review`); the
  Codex plugin for Claude Code (plugin `codex` in the marketplace `openai-codex`, repository
  `openai/codex-plugin-cc`, `/codex:review`); the LSP plugins for Go, Python and C/C++
  (`gopls-lsp`, `pyright-lsp`, `clangd-lsp` in the marketplace `claude-plugins-official`, each
  needing its language server installed), used by the verifier for relational
  questions such as "is this path actually called".
- Red tier only: the built-in `security-review` skill, as an extra candidate source.
- Optional, used when present: `ast-grep`, for structural search.
- Not used: `pr-review-toolkit` (per-topic reviewers, which this design rejects, and it covers
  ground that belongs to `verify`); `semgrep` and `gitleaks` (machine checks, which belong to
  `verify`).
- At start the skill checks which parts are installed. For a missing part it tells the user
  how to install it, continues without it, and marks the output "incomplete".

Scope and placement

- One entry point: the skill, called locally without `verify`. No layer-7 entry is built.
- The output file follows the layer-7 `findings.json` contract of the verification design
  field for field, so that it can later be wrapped as `[layer7].command` without a converter.
- What `verify` settles by machine is kept out: build, lint, types, running tests, test
  strength. Minimising overlap with `verify` is a design goal.
- Review target: code diffs only. Reviews of documents, plans and specs stay with the existing
  `jflow-review` role.
- Languages: Go, Python, some C/C++.

What the reviewer looks for

- Two things only: (1) whether the change meets its acceptance criteria and intent, (2)
  behaviour and security defects that this change adds.
- Not looked for: style and lint items, test strength, problems that existed before the
  change.
- The reviewer does not run build, lint or tests. When a `verify` run result exists, it reads
  only the summary (verdict per layer) and does not report what `verify` already failed. When
  no result exists, the output lists those items as "not checked".

Input

- The reviewer gets exactly four things: the diff from the merge base; the intent (2-3 lines)
  and the acceptance criteria; the rule file read from the base branch; read access to the
  repository.
- Not given: the implementer's reasoning, commit messages, agent reports.
- Called without intent and acceptance criteria: the skill does not refuse. It runs the defect
  search only and writes "intent check skipped" in the output.
- Rule file: one `REVIEW.md` per repository, read from the base branch so that a change cannot
  edit the rules it is reviewed under. Without the file, the default rules apply.

Pipeline

- Stages: find, merge candidates, independent verification with repro, deduplication, cap.
- Find stage: our own find prompt is the default and always runs. The installed review skills
  are extra candidate sources that can be switched on and off. They run independently, and
  their findings are merged into one candidate list.
- Reason for this shape (compared against "built-in skill finds, we only verify" and "two
  complete reviewers side by side"): the review still works when a built-in skill changes or
  cannot run; one prompt of ours runs the same on both vendors; overlap with `verify` and the
  input restrictions can be stated at find time; every finding, whatever its source, passes the
  same verification. The cost accepted is maintaining our own find prompt.
- Intent check: a separate prompt of ours that looks only at "does the change meet the
  acceptance criteria".
- No per-topic specialist reviewers. The split is by stage.
- Verification: one new subagent per finding, given only the claim and the code. A finding
  stays only when the verifier confirms it by a cited code path or a repro. Unconfirmed
  findings are dropped from `findings.json` and written to a separate record file, used later
  for evaluation.
- Repro: where it can, the verifier writes a repro (a failing test or a command) into the
  `repro` field and runs it once in a temporary worktree. The result is marked "self-checked"
  only. Any blocking verdict remains `verify`'s.
- Severity: `high`, `medium`, `low`. At most 3 `low` findings per review. With no findings the
  result says "none".
- Blocking: the system blocks nothing; it reports. Inside `verify`, the verification design's
  rule stands unchanged: only a finding whose repro fails as claimed blocks.

Risk tier and vendors

- The design lets either Claude or Codex be the reviewer. Call the configured reviewer vendor
  A and the other vendor B.
- First version: A is Claude only. When the settings name Codex as the reviewer engine, the
  skill says "Codex as reviewer is not supported yet" and stops. Codex still takes part as B
  in the red tier.
- The tier follows the green / yellow / red rules of the verification design (changed paths
  and size), written as rules in the skill md.
- Run amounts (starting values, tuned with the evaluation set):
  - green: our find prompt once on A, plus the intent check.
  - yellow: green plus A's built-in review skill.
  - red: yellow plus B's built-in review skill (A is Claude: `codex review`; A is Codex:
    Claude `code-review`), plus `security-review`.
- Verification is always done by A.
- Red tier with B unable to run (not installed, login expired, quota): finish with A alone and
  write "no cross review" in the output.

Settings

- The review system has its own settings file. Vendor, model and effort are not fixed in the
  role files' front matter.
- At start the skill reads the settings and passes model and effort to each subagent it
  starts. The values come from the user's jflow settings; the path and the mapping from jflow
  keys to the values the reviewer needs live in our settings file and can be changed freely,
  because the jflow settings are expected to change. The review system only reads them.
- Settings source: `~/jflow/setup/engines.yaml` (`format: 1`, then one line per role under
  `roles:`). The reviewer reads the existing `roles.review` line as it is: `engine` is vendor
  A, `model` the model, `effort` the effort. It gets no role line of its own. When `effort` is
  absent the engine's default applies and the skill passes none.
- When the settings or a needed value are missing: no silent default. The skill says what is
  missing and asks the user.

Re-review

- Called again after a fix: it checks only whether the findings of the previous
  `findings.json` are resolved, and accepts new findings only at `high`. At most 2 rounds.

Failure handling

- One candidate source fails or returns unusable output: drop that source, continue, and mark
  the output "incomplete".
- A verifier run fails: that finding counts as unconfirmed and is dropped (and recorded).
- Every source fails: write no `findings.json` and say so, so that a failed review never looks
  like "no findings".
- There are no exit codes, because there is no script. Incomplete and failed runs are shown by
  the first lines of the report and by whether `findings.json` exists. (inferred)

Output

- Results go to files only: `findings.json` and a readable Markdown report. The format checker
  runs on `findings.json` before the skill reports the review as done.

## Testing

- Format checker: unit-tested on valid files, each kind of malformed file, and the `low` cap.
- Everything else (stage order, deduplication, tier decision, prompt quality) is judged on the
  evaluation set only, because it is model behaviour following md rules. (inferred)
- Evaluation set: starts small, 20-30 changes mixing changes with a planted bug and clean
  changes. Measured: recall on planted bugs and the number of false findings on clean changes.
  It chooses the source mix and run counts, and doubles as a regression check when an installed
  skill changes with a new version.
- Similar tests that exist: none for review.

## Out of scope

- Posting comments to GitHub PRs.
- Automatic fixes.
- Approval authority.
- Review of documents, plans and specs.
- CI integration.
- Building the layer-7 entry of `verify`.
- An acceptance-rate dashboard.
- Collecting the evaluation set.

These stay out of the first version, but the structure must allow each to be added on outside
request without reworking the pipeline.

## Done when

1. The skill, the three role files, the reference files and the `REVIEW.md` template exist in the personal settings repository, and the skill can be called in Claude Code.
2. Called on one diff, the skill produces `findings.json` and a Markdown report, and the format checker accepts that `findings.json`.
3. `findings.json` matches the layer-7 format of the verification design field for field.
4. The explanatory document has a table that states, for each layer of the verification tool, whether the review system overlaps with it.
5. The explanatory document lists the installed parts, how to install each, and what happens when one is missing.
6. The explanatory document gives the way to build the evaluation set and its scoring rules.

## Open questions

- `~/jflow/setup/engines.yaml` does not exist on this machine yet and its real default values
  are not decided. Until it exists the skill takes the "missing settings: ask the user" path.
- Codex as reviewer (after the first version): the find, intent check and verify roles would
  run through `codex exec` with the shared prompt files (`-m`, `-s read-only`,
  `--output-schema` exist). Not yet tried.
- `codex review` fails with the current Codex settings: the configured model is refused for
  the account (HTTP 400, "not supported when using Codex with a ChatGPT account"). Until the
  user fixes the model or the login, the red tier has no cross review. The same run showed
  `sandbox: danger-full-access` and `approval: never`; the skill should call `codex review`
  with a read-only sandbox.
- `security-review` is listed for subagents but has not been run in this check.
- The form of the Codex entry file.
- The final run amounts per tier.

## Checked on 2026-12-05

- The built-in `code-review` skill runs non-interactively: `claude -p "/code-review low
  main...feature"` found a planted bug in a scratch repository in about 8 seconds.
- A subagent has the Skill tool and can call `code-review`; the skill runs as a forked
  background agent and its result arrives later as a notification. The fork runs in the
  caller's working directory and the skill takes no repository path, so the review must be
  started from inside the repository under review.
- Its output is free text, one line per finding: `path:line — severity — description. Fix:
  ...`. No JSON, no confidence field. The severity words are its own (`important`, and by its
  documentation `pre_existing` and `nit`), so the skill md needs a mapping to `high` /
  `medium` / `low` and a rule that drops `pre_existing`.
- What the built-in skill reads (commit messages, CLAUDE.md) could not be observed, so the
  input restriction of this design cannot be enforced on that source.
- Plugin names: `gopls-lsp`, `pyright-lsp` and `clangd-lsp` in the marketplace
  `claude-plugins-official`; plugin `codex` in the marketplace `openai-codex` (repository
  `openai/codex-plugin-cc`), with the commands `/codex:review` and `/codex:adversarial-review`.
- Installed on this machine: Codex CLI 0.164.0 and `clangd`. Missing: `gopls`, `pyright`,
  `ast-grep`, and all of the plugins above.
