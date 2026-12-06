---
name: jreview
description: Reviews one code diff for unmet acceptance criteria and for behaviour and security defects the change adds; every candidate is checked by an independent verifier, and the result is findings.json (layer-7 format) plus report.md. Use when asked to review a branch or diff with jreview.
---

# jreview

You are the main session. Run the stages below in order. You start every role as a new
general-purpose subagent; you never review code yourself. Reports only; blocks nothing.
Write every file of a run in the run folder (stage 6); never edit the code under review.

## 0. Skill folder

The skill folder is the folder of this `SKILL.md`: the path you were told to follow, or the
base directory given when it was called as a skill. Call it `<skill>`. Every path below that
starts with `roles/`, `references/`, `bin/` or `settings.yaml` is relative to `<skill>`.
Subagents never read `<skill>`: you read the text they need and put it into their prompt.

## 1. Arguments (from what the user said)

- base branch (default: the branch `origin/HEAD` points at, else `main`, else `master`);
- intent: text or a file (optional); acceptance criteria: a file (optional);
- `verify` record: path of a `record.json` (optional);
- `--previous <run folder>` (optional; makes this a re-review);
- `--settings <file>` (default `<skill>/settings.yaml`);
- `--vendor <engine>`, `--model <model>`, `--effort <effort>` (optional overrides).

## 2. Preflight (writes nothing; every stop here leaves no file)

1. `git rev-parse --show-toplevel` must succeed; that is `<repo>`. Work from `<repo>`.
2. `<mb>` = `git merge-base <base> HEAD`; none: say so and stop.
3. `<head>` = `git rev-parse HEAD`. From now on use `<head>`, never `HEAD`.
4. Uncommitted = `git status --porcelain -- . ':!.jreview'` is not empty.
5. `git diff --quiet <mb> <head>` exits 0 (empty diff): with uncommitted changes say "only
   committed changes are reviewed" and stop; otherwise say "nothing to review" and stop.
6. Scope: some changed file must be kind code (`references/tiers.md`) with extension `.go`,
   `.py`, `.c`, `.h`, `.cc`, `.cpp`, `.cxx`, `.hh`, `.hpp` or `.hxx`. None: say "not reviewed:
   jreview reviews only changes to Go, Python and C/C++ code, and this diff changes none",
   list the changed files with their kind (at most 20, then "and N more"), and stop. This also
   refuses diffs of only tests, config, migrations, deploy or docs, which tiers.md rates red.
7. With `--previous <dir>`: refuse unless `<dir>/report.md` and `<dir>/findings.json` exist
   and the report has `status:` other than `failed` and `round: 1`. A `round: 2` folder, or
   any `<repo>/.jreview/*/report.md` whose `previous:` line names `<dir>` already: say "at
   most 2 rounds" and stop.

## 3. Settings

1. Read the settings file (`--settings`, else `<skill>/settings.yaml`). Missing: say so, stop.
2. Without `--vendor` and `--model`: read `engines_file` (expand `~`); its `format` must be
   `1` (else say so and stop); in its line `roles.<role>` take `engine_key`, `model_key`,
   `effort_key` (`engine`, `model` required). With both `--vendor` and `--model`: use them, skip
   the engines file, `--effort` optional. Only one of the two: ask for the other.
3. Missing settings file, engines file, role line, engine or model, or a model with no entry in
   `model_map`, or an effort with no entry in `effort_map`: name exactly what is missing (the
   path or key), ask the user for it, stop. No default is guessed.
4. Engine `codex`: say "Codex as reviewer is not supported yet" and stop. Any engine other
   than `claude` or `codex`: say "unknown engine <value>" and stop.
5. `<model>` = `model_map[model]`; `<effort>` = `effort_map[effort]` or none. Every subagent
   you start gets `model: <model>` and, only when `<effort>` is not none, `effort: <effort>`.

## 4. Tier

Follow `references/tiers.md` with `<mb>` and `<head>`. Keep tier and reason for the report.

## 5. Parts

Run the checks of `references/parts.md`. A required part this tier and diff need that is
missing: status `incomplete`, listed with its install command. Build the line
`tools you can use: ...` (parts.md) for the roles. Note which sources the tier calls for.

## 6. Packet

1. Add `.jreview/` to the file `git rev-parse --git-path info/exclude` names, if missing.
2. `<run>` = `<repo>/.jreview/<UTC yyyymmddTHHMMSSZ>-<short head>/`; make `packet/`,
   `candidates/`, `verifiers/`. Write `report.md` at once with the single line
   `status: failed (not finished)`; stage 12 replaces it last (a cut-off run shows it).
3. `packet/diff.patch` = `git diff <mb> <head>`; `packet/intent.md` = the intent or `(none)`;
   `packet/acceptance.md` = the criteria or `(none)`; `packet/rules.md` =
   `git show <base>:REVIEW.md`, else a copy of `references/default-rules.md`;
   `packet/verify-summary.md` per `references/output-format.md` when a `verify` record was
   given and its `commit` equals `<head>`, else `(no verify record given)`. A record for
   another commit is not used; say so in the report's notes.
4. Never copy commit messages, `git log` output or agent reports into the packet.
5. `git worktree add --detach <repo>/.jreview/worktrees/<run name>-head <head>` (every worktree
   of a run is `.jreview/worktrees/<run name>-...`, so removing it leaves no folder). Find and
   intent always read it, never `<repo>` (earlier runs' folders, uncommitted changes). With
   uncommitted changes, note in the report that they were not reviewed.
6. Give roles the packet inline: the contents of the five packet files, each under a line
   `--- <file name> ---`. Never give them a path under `.jreview/` other than their worktree.

## 7. Find (in a re-review go to stage 13 instead)

Start the sources the tier calls for (`references/tiers.md`) that are on in `sources`, all
in parallel, each a new subagent (`model`, `effort` per stage 3) started in the background
(`run_in_background: true`) unless said otherwise. Save every raw reply in
`candidates/<source>.txt`.

Time limit: with each batch (the sources here, each verifier batch in stage 9) start a new
background Bash command `sleep <timeout_s>` and keep the task id it returns. If its
completion notice arrives while subagents of that batch are still running, stop those with
TaskStop (their task ids) and count them as failed. When the batch has returned first, stop
the timer with TaskStop and its task id; if that fails, ignore its later notice. Never use
`pkill`, `kill` or any command that stops processes by name or pattern.

- `find` (always): prompt = text of `roles/find.md`, then `repository: <head worktree>`,
  `packet:` (inline, stage 6.6), the tools line.
- `intent` (only when acceptance criteria exist; otherwise "intent check skipped: no
  acceptance criteria"): prompt = text of `roles/intent.md` plus the same inputs.
- `code-review` (yellow, red): prompt: "Call the Skill tool with skill `code-review` and args
  `<level> <mb>...<head>` (level and target from `code_review` in the settings for this tier).
  It may finish later as a notification; wait for it. Reply with the full result text
  unchanged." Output lines: `path:line — severity — text`.
- `security-review` (red): prompt: "Call the Skill tool with skill `security-review` with no
  args. Wait for its result. Reply with the full result text unchanged." It takes no
  arguments and reviews the checked-out branch against `origin/HEAD`. Run it only when the
  working tree is at `<head>` and `git rev-parse origin/HEAD` succeeds; otherwise the source
  fails. When `origin/HEAD` is not `<base>`, say so in the report's notes. Output blocks:
  `# Vuln N: <title>: \`path:line\`` with `Severity:`.
- `codex-review` (red): not a subagent. Run with Bash (tool timeout `<timeout_s>` seconds):
  `<codex_command> review --base <mb> -c sandbox_mode="read-only"` in `<repo>` (the SHA form
  of `--base` is untested; probe 3 used a branch name). Not installed, non-zero exit, or
  output saying the review was interrupted: source failed, "no cross review". Exit 0 without
  that text is a success, also with zero findings (`cross review: yes`). Switched off in
  `sources` while the tier is red: `cross review: no cross review`, status `incomplete`.
- `candidates-file` (when its value is a path): read that JSON list
  (`references/output-format.md`).

A source that fails, times out or returns output you cannot read: list it in
`sources failed` with the reason; status `incomplete`. Do not guess its findings.

## 8. Merge

1. Turn every source's output into rows of `candidates.json` (`references/output-format.md`):
   ids `C1`, `C2`, ... in source order find, intent, code-review, security-review,
   codex-review, candidates-file. Map severities to `order_severity` by
   `references/severity.md`. Intent rows: only `not met`, claim = the row's `claim`; if its
   `text` differs from that numbered line of `packet/acceptance.md`, put the file's line in
   the claim in place of the quote (the criterion as written, not as copied).
2. Built-in `pre_existing` items: outcome `dropped:pre-existing`, not verified.
3. With a `verify` summary: drop claims the `covered-by-verify` rule names (outcome
   `dropped:covered-by-verify`).
4. Every source failed: status `failed`; write only `report.md`, `candidates.json`; go to 15.

## 9. Verify

Order: intent rows, then by `order_severity` (high, medium, low), then by id. Verify at most
`max_candidates`; the rest are `not-verified` and their count goes to
`candidates not verified`, status `incomplete`. Run at most `max_parallel_verifiers` at once,
with the timer of stage 7. For each candidate:

1. `git worktree add --detach <repo>/.jreview/worktrees/<run name>-<id> <head>`.
2. Start one new subagent in the background: text of `roles/verify.md`, then
   `claim: <path>:<line>: <claim>`, `kind: acceptance criterion` for intent rows else
   `kind: defect`, `repository: <worktree>`, `merge base: <mb>`, `mode: review`,
   `severity criteria:` (the table of `references/severity.md`, then the text of
   `packet/rules.md` headed "review rules of the repository (base branch)"), the tools line.
   Nothing else: not the source, not the evidence, not other candidates.
3. Save its raw reply in `verifiers/<id>.txt`. After it returns or fails:
   `git worktree remove --force <worktree>` and `git worktree prune`, in every case.
4. `confirmed` with a cited path or a failed repro: keep, with the verifier's severity
   (intent rows: `high`). `unconfirmed`: `dropped:unconfirmed`. `pre-existing`:
   `dropped:pre-existing` (never for an intent row: treat that reply as verifier failure).
   Failure or no JSON block in its one reply: `dropped:verifier-failed`, status `incomplete`;
   do not ask it again.
5. A kept finding takes `path` and `claim` from the candidate, `line` from the verifier's
   `line` when given (else the candidate's), and `repro` only when `repro_result` is
   `failed as claimed` (else `repro: null`).
6. Merge-base check, for every kept finding of kind `defect` with a repro (never an intent
   row): `git worktree add --detach <repo>/.jreview/worktrees/<run name>-<id>-base <mb>`; run
   the repro there once from its root (Bash tool timeout 120 s; write no file elsewhere):
   - `cmd`: run `cmd`; it fails the same way when the exit code equals `expect_exit`.
   - `test` (Python): write `code` to `file` in that worktree, run
     `python3 -m pytest -q -p no:cacheprovider '<test>'`; it fails the same way when pytest
     exits 1 and the test fails with `AssertionError`. An import, name or attribute error
     means the tested code is new: not the same way. Other languages: not run.
   Failed the same way: `dropped:pre-existing`, evidence "repro fails the same way at the
   merge base" plus its last output line. Anything else (passes, other exit code or error,
   timeout): keep it. Note the result for the report; remove the worktree as in 9.3.

## 10. Deduplicate

Confirmed findings with the same path, lines within 3 of each other, and the same defect by
the claim's meaning are one finding. If one of them is an intent row, keep the intent row (it
stays `high` with its claim, which quotes the criterion); when it has no repro and another of
them has one that failed as claimed, the kept finding takes that repro. Otherwise keep the one
with the stronger evidence (a repro that failed as claimed beats a cited path), on a tie the
lower candidate id. The others get `dropped:duplicate-of:<kept candidate id>`.

## 11. Cap

Keep at most 3 `low` (strongest evidence first); the rest `dropped:over-low-cap`. Fill the
`outcome` of every row in `candidates.json`; no row stays empty.

## 12. Write and check (in this order; `report.md` is always last)

1. Number kept findings `F1`, `F2`, ... (high, then medium, then low; in a re-review keep the
   previous ids and number new ones after the highest). Write `findings.json` with
   `schema: 1`, `reviewer.label` from settings, and per finding only `id`, `path`, `line`,
   `severity`, `claim`, `repro`.
2. Run `python3 <skill>/bin/check_findings.py <run>/findings.json`. Any non-zero exit is a
   failure: fix the reported lines once and run it again. A second failure: rename the file to
   `findings.invalid.json`, status `failed`.
3. Write `candidates.json` (every outcome filled) and `dropped.json`.
4. Write `report.md` (`references/output-format.md`), replacing the stage 6 placeholder, with
   the checker's last output line in `checker:`.

## 13. Re-review (when `--previous` passed stage 2)

Instead of stages 7 and 8:

1. For each finding of `<previous>/findings.json`: worktree as in stage 9, verifier with
   `mode: re-review`, the finding as the claim and its `repro` if any. Row source `previous`.
   `still-present`: keep (same severity). `resolved`: outcome `resolved`, listed with its
   evidence in `## Resolved`. `not-rechecked` or verifier failure: keep, list in
   `## Not rechecked`, status `incomplete`.
2. Run `find` once (stage 7 inputs, with its timer); verify its candidates as in stage 9.
   A confirmed one with the same path and defect (by meaning; lines are not compared, they
   belong to different heads) as a previous finding is `duplicate-of:<previous id>`; if that
   one was `resolved`, it goes back to still-present (previous severity, the new repro). Drop every
   other confirmed one that is not `high` as `below-high-in-re-review`. The intent role does
   not run in a re-review (`intent check: skipped: re-review`).
3. `findings.json` = still-present and not-rechecked previous findings plus the new `high`
   ones. `report.md`: `round: 2`, `previous: <previous>`. Then stages 11 and 12.

## 14. Failure rules

- One source fails: drop it, continue, `incomplete`.
- A verifier fails: `verifier-failed` in `dropped.json` (re-review: `not-rechecked`).
- Every source fails: no `findings.json`, status `failed`.
- Red tier and the Codex cross review did not run (failed, not installed, or switched off in
  `sources`): `cross review: no cross review`, `incomplete`.
- Any stop before stage 12 leaves no `findings.json`.
- Before ending, always: remove every worktree `<repo>/.jreview/worktrees/<run name>-*` still
  there (`git worktree remove --force`, `git worktree prune`); nothing else is deleted. Other
  runs' worktrees: name them in the final message, do not remove them.

## 15. Final message

Status, counts by severity, the paths of `findings.json` (or "none written") and
`report.md`, and the missing parts with their install commands.
