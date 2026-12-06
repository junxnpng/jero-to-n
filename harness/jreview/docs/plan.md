# jreview implementation plan

Date: 2026-12-05 · Implements: `spec.md` in this folder · Written by: Claude Fable 5.2, effort
medium · Status: revision 3.

Reviews (both by Claude Fable 5.2, effort high, each a new session):
- Round 1, `plan-review.md`: `verdict: fix`, 1 High, 9 Medium, 7 Low. Handled in revision 2.
- Round 2, `plan-review-2.md`: `verdict: pass`, 0 High, 10 Medium, 11 Low. Handled in this
  revision. Revision 3 has not been reviewed again; by the review rules a pass does not need
  another round.
- A Codex Astra review was asked for and then withdrawn by the user.

Section 7 says how each finding was handled.

**Known side effect of this folder, accepted for now by the user:** while
`jun-harness/jreview/` exists, the repository's build refuses to run (`tools/merge.py` allows
only `AGENTS.md`, `claude/`, `codex/`, `docs/` under `jun-harness/`), and
`sync-from-vault.sh --apply` would delete the folder once it is committed unless the relay has
it too. `jun-harness/jverify/` has the same two problems. This plan does not fix them
(section 5). A backup of this folder is kept under `~/Documents/backup/`.

The spec is fixed. This plan says what files are made, in what order, and how each step is
checked. Where the spec leaves a choice to the implementer, the plan lists it under "Choices
this plan makes".

The verification design the spec refers to is `jun-harness/jverify/design.md` (section 7.8
`findings.json`, section 7.4 `record.json`, section 4 grade rules).

## 1. What gets built

```
jun-harness/jreview/                source of truth for everything (set by the user)
  spec.md, plan.md, plan-review*.md (exist)
  README.md                         the explanatory document the spec asks for
  SKILL.md                          entry: the numbered stages of step 4
  settings.yaml                     the review system's own settings (step 2)
  roles/
    find.md                         find prompt (shared, harness-neutral)
    intent.md                       intent-check prompt (shared)
    verify.md                       verify prompt, one finding per run (shared)
  references/
    severity.md                     high / medium / low criteria, mapping from other sources
    output-format.md                findings.json, candidates.json, dropped.json, report.md
    default-rules.md                review rules used when the repo has no REVIEW.md
    tiers.md                        green / yellow / red rules and run amounts
    parts.md                        installed parts: needed when, check, install, if missing
  templates/
    REVIEW.md                       template a repository copies to its root
  bin/
    check_findings.py               format checker for findings.json (the only product code)
  tests/
    test_check_findings.py          unit tests of check_findings.py
    fixtures/findings-7.8.json      the example of design section 7.8, copied unchanged
    fixtures/record-7.4.json        the example of design section 7.4, and a copy with one
    fixtures/record-7.4-fail.json     layer set to `fail`
    make_scratch.sh                 builds the scratch repository used by steps 0-7
    fake-codex/codex                answers `--version` with 0 and fails `review` with 1
```

Every file of this work is under `jun-harness/jreview/`. The plan changes no file outside
that folder. Installing the skill is a separate script, written later (user's decision).

## 2. Choices this plan makes

- C1. Source of truth is `jun-harness/jreview/` (user's decision). Until the install script
  exists, the skill is used by path: a Claude Code session is told to follow
  `jun-harness/jreview/SKILL.md`. Consequences, all written into `SKILL.md`:
  - Stage 0 finds the skill folder: the folder of the `SKILL.md` the session read, or the base
    directory it was told when called as an installed skill. Every other path is relative to it.
  - The main session reads the role text and the reference text a subagent needs and puts them
    into the subagent's prompt or copies them into `packet/`. A subagent is never told to read
    a path outside the working folder of the repository under review.
  - `SKILL.md` relies on nothing that only works for an installed skill (`$ARGUMENTS`,
    `allowed-tools`, `model` or `context` in the front matter). Arguments are read from what
    the user said.
- C2. Role files are plain md passed as the prompt of a general-purpose subagent. They are not
  agent definitions, because an agent definition fixes the model in its front matter.
- C3. Run folder: `<repo>/.jreview/<UTC timestamp>-<short head sha>/` holding `packet/`,
  `candidates/` (raw output per source), `candidates.json`, `findings.json`, `dropped.json`,
  `report.md`. The skill adds `.jreview/` to the file `git rev-parse --git-path info/exclude`
  names. No role may read an earlier run's folder.
- C4. `check_findings.py` is Python 3.9-compatible, standard library only. It also rejects
  more than 3 `low` findings, so the cap is enforced by code as well as by rule.
- C5. Severity. The verifier assigns the final severity of every finding, with one exception:
  a candidate from the intent check (`not met`) carries the criterion's text in its claim and
  is `high` by rule. A severity written by a finder or a built-in source is used only to order
  candidates. From the built-in `code-review`: `pre_existing` is dropped before verification;
  `important` and `nit` are ordinary candidates (ordered as medium and low).
- C6. Order follows the spec: every merged candidate is verified, then duplicates are removed,
  then the cap is applied. To bound cost there is a safety limit of candidates per run and a
  limit of verifiers running at once, both values in `settings.yaml` (start: 20, the design's
  `[layer7] max_findings`, and 5). Over the limit, candidates are verified in this order:
  intent-check candidates, then by the finder's severity, then by source order; the rest are
  recorded in `dropped.json` as `not-verified`, `candidates not verified: N` goes into the
  first lines of the report, and the status is `incomplete`.
- C7. Repro worktrees are made and removed by the main session: after preflight has fixed the
  head SHA, one `git worktree add --detach <path> <sha>` per candidate at
  `<repo>/.jreview/worktrees/<run>/<candidate id>/` (inside the working folder, outside the
  run folder, already excluded by C3); the verifier gets only that path as "the repository";
  afterwards the main session runs `git worktree remove --force <path>` and
  `git worktree prune`, also when the verifier failed. If probe 4 (step 0) shows that a
  subagent cannot write and run there, the verifier only returns the `repro` and the main
  session writes it into the worktree and runs it once.
- C8. Tier from the diff alone. Design section 4.2 also uses a task id, the number of users of
  a changed symbol, the time-of-day level and bundle re-grading; jreview has none of those
  inputs and leaves them out. It applies the path and size rules to `git diff --numstat` and
  `--name-only`, and the content patterns of section 4.4 to the added lines of
  `git diff -U0`, and takes the higher tier when unsure.
- C9. Rounds: the first review is round 1, a re-review is round 2, a call that would be round
  3 is refused. The round is written in `report.md`; `--previous` takes the previous run folder.
- C10. Time limit (value in `settings.yaml`, start 600 seconds, the design's `[layer7]
  timeout_s`). How it is measured: when a batch of sources or verifiers is started, the main
  session also starts one background timer of that length; if the timer's notice arrives
  first, the subagents that have not returned are stopped and counted as failed. A source
  called through Bash gets that value as its explicit timeout. If step 0 shows the main
  session cannot stop a waiting subagent, the README says so under known limits.
- C11. The Codex plugin (`/codex:review`) is listed as a part but not used in the first
  version; the red tier calls the Codex CLI through the `codex_command` of `settings.yaml`.
- C12. Intent given without acceptance criteria: the intent check does not run, the intent
  text still goes into the packet for the finder, and the report says "intent check skipped:
  no acceptance criteria".
- C13. Where probes and test runs happen: always in a session whose working folder is the
  scratch repository, because the built-in skills review the caller's working folder. The
  implementing session starts each one in the background as
  `cd <scratch> && claude -p "<instruction>" --add-dir <jreview folder> --allowedTools <list>`
  with an explicit timeout; step 0 fixes the exact command and the list of allowed tools, and
  the same list goes into the README under "how to call it by path". Runs that cannot work
  without prompts are started by the user interactively, and the README says which.
- C14. Re-review verdicts are three, because "unsure" must not read as "fixed":
  `still-present` (confirmed; stays in `findings.json`), `resolved` (only with evidence: the
  previous repro no longer fails in the new head's worktree, or a cited code path shows the
  behaviour is gone), `not-rechecked` (verifier failed or could not tell; the finding stays in
  `findings.json` and the status is `incomplete`).

## 3. Steps

Each step ends with a check that can fail. A step is done only when its check passes.

### Step 0. Scratch repository and four probes

- `tests/make_scratch.sh <dir>` (`set -euo pipefail`, usage text, refuses when `<dir>`
  exists): a small Python repository with a base branch that carries a `REVIEW.md` and one
  pre-existing defect in the file the `yellow` change touches, and these branches: `bug` (the
  planted median defect), `bug-fixed` (`bug` plus the fixing commit), `clean` (a correct
  change), `yellow` (a yellow-tier change with one planted defect), `red` (a change under a
  sensitive path with one planted security defect), `rules-edit` (edits `REVIEW.md`). Beside
  the repository: `engines.yaml` (`format: 1`, one `roles.review` line),
  `engines-no-effort.yaml`, and settings copies that point at them.
- Fix the start command of C13 and its allowed-tools list.
- Probe 1: a subagent calls the built-in `code-review` with a fixed level and target
  (`low <base>...<sha>`), waits for the notification and returns the result text to the main
  session; record the time taken and whether the main session can stop it while it waits.
- Probe 2: the same for `security-review`; record which arguments it takes and what it
  reviews.
- Probe 3: the start output of `codex review --base <base> -c sandbox_mode="read-only"` shows
  `sandbox: read-only`.
- Probe 4: the main session makes a worktree as in C7; a subagent started as in stage 9
  writes one test file there and runs it once; the main session removes the worktree. Record
  whether a permission prompt appeared, whether it was denied, and which allow rule is needed.
- Outcome rules: probe 1 or 2 fails → that source is called as
  `claude -p "/<skill> ..."` through Bash instead; if that fails too, the source is switched
  off in `settings.yaml` and the README says so. Probe 3 fails → `codex-review` stays off and
  red reports "no cross review". Probe 4 fails → the fallback of C7.
- Check: `shellcheck -x -S style` reports nothing for the two shell files; the script builds
  all branches; each probe has a written result (worked, or the exact error) in `README.md`
  under "Checked".

### Step 1. Format checker and its tests (tests first)

- Order: (1) a stub `check_findings.py` that always exits 0; (2) the tests; (3) see every
  rejection test fail for its own reason; (4) the real checker.
- Usage: `check_findings.py <findings.json>`; exit 0 and `ok: N findings` when valid; exit 1
  and one line per problem (`<json path>: <what is wrong>`); exit 2 on usage error or
  unreadable file.
- Checks against design section 7.8: `schema` equals 1; `reviewer.label` non-empty string;
  `findings` a list; each finding has `id` (unique, non-empty), `path` (relative, no `..`),
  `line` (integer >= 1), `severity` (`high`, `medium`, `low`), `claim` (non-empty), `repro`
  (null, or `kind: "cmd"` with non-empty `cmd` and integer `expect_exit`, or `kind: "test"`
  with `file`, `test`, `expect: "fail"`, `code`). For `schema`, `line` and `expect_exit`,
  `true` and `1.0` are rejected. Unknown keys are an error. At most 3 `low`.
- Tests: `fixtures/findings-7.8.json` passes unchanged; empty `findings` passes; one failing
  case per rule; 4 `low` fail; non-JSON exits 1; missing file exits 2.
- Check: `python3 -m pytest jun-harness/jreview/tests/` passes on Python 3.9; the rejection
  tests were seen failing against the stub; `python3 -m py_compile` passes (no Python linter
  is installed on this machine; the README says so).

### Step 2. Settings and reference files

- `settings.yaml` (the spec's "own settings file"): `engines_file` (default
  `~/jflow/setup/engines.yaml`); `role` (default `review`) and the three key names read from
  it; `model_map` (value in `engines.yaml` → the model name a subagent accepts) and
  `effort_map`; `sources` on or off (`code-review`, `security-review`, `codex-review`, and
  `candidates-file: <path>`, off by default, which stage 7 reads like any other source and
  which the evaluation set can use too); `codex_command` (default `codex`); the `code-review`
  level and target per tier (the only place this value lives; `tiers.md` points here); the
  limits of C6 and C10. A model with no entry in `model_map` is "missing settings".
- `severity.md`: high (breaks the intent or an acceptance criterion, loses data, or opens a
  security hole), medium (wrong behaviour on a reachable path that is none of those), low
  (real but minor, at most 3), and C5.
- `output-format.md`:
  - `findings.json` as checked in step 1.
  - `candidates.json`: one row per merged candidate (candidate id, source, path, line, claim),
    filled after stage 11 with its outcome (finding id, or the `dropped` reason).
  - `dropped.json`: finding fields plus `source` and `reason`: `unconfirmed`,
    `verifier-failed`, `duplicate-of:<id>`, `pre-existing`, `covered-by-verify`,
    `not-verified`, `over-low-cap`, `below-high-in-re-review`.
  - `report.md` first lines: `status` (`complete` / `incomplete` / `failed`), `round`,
    `previous`, `tier` and reason, engine, model, `effort: <value | none>`, head SHA,
    uncommitted changes yes/no, sources run, sources failed, sources off, parts missing,
    `cross review`, `intent check`, `candidates not verified`, and the items "not checked"
    because no `verify` result was given. Then: "acceptance criteria" (one row per criterion:
    verdict, code location, confirmed by the verifier or not; `cannot tell` and an unconfirmed
    `not met` stay listed as "not shown to be met"); findings by severity with path:line,
    claim, evidence, source, repro and its "self-checked" result; in a re-review the
    `resolved` and `not-rechecked` lists.
  - `packet/verify-summary.md`: one line per layer of the `verify` record (`n`, `name`,
    `status`), nothing else. Rule for `covered-by-verify`: the claim is about build, lint,
    types, a failing test or test strength, and that layer's status is `fail`.
- `default-rules.md`: the spec's two targets and three exclusions as rules for a reviewer.
- `tiers.md`: rules per C8 with the exact commands; run amounts per tier from the spec.
- `parts.md`: one row per part with: needed when (tier, language), check command, install
  command, behaviour when missing. A required part for this diff and tier that is missing
  makes the run `incomplete`; the optional part (`ast-grep`) is only listed. The exact
  read-only `codex review` command from probe 3. The line of C11.
- Check: the check command of every part is run once on this machine and its result written
  down (expected today: Codex CLI and `clangd` present, the rest missing); every value the
  checker accepts or rejects is stated the same way in `output-format.md`.

### Step 3. Role prompts

- Common to all three: must not read `git log`, commit messages, agent report files or any
  `.jreview/` folder; get one line "tools you can use" from stage 4 (definition-and-reference
  lookup, structural search) and fall back to plain search without them; name no model,
  vendor or tool product; end with the exact output shape.
- `find.md`. Input: the packet (diff, intent, acceptance criteria if any, rules, `verify`
  summary if any) and a repository path at the fixed head. Task: behaviour and security
  defects this change adds. Must not: run build, lint or tests; report style, lint items,
  test strength, pre-existing problems, or anything the `verify` summary already failed.
  Output: a JSON list of candidates (`path`, `line`, `severity`, `claim`, `evidence`), or an
  empty list with "no finding worth fixing". States that an empty list is a good answer.
- `intent.md`. Input: the same. Task: per acceptance criterion `met`, `not met` or
  `cannot tell from the code`, with the code location; each `not met` becomes a candidate
  whose claim quotes the criterion. Nothing else is reported.
- `verify.md`. Input: one claim (path, line, claim text), one repository path (the worktree of
  C7) and the merge-base SHA; not the finder's evidence, not the other candidates. Task: try
  to show the claim is wrong; confirm only with a cited code path (file and line per hop) or a
  repro that fails as claimed; for a behaviour that is missing, name the place where it would
  have to be and show it is absent, or give a repro. Also answer "is the same defect present
  at the merge base (`git show <sha>:<path>`)?"; if yes the result is `pre-existing`. Output:
  `confirmed`, `unconfirmed` or `pre-existing`; severity; evidence; optional `repro` in the
  7.8 shape and the result of running it once in the given path. Default when unsure:
  `unconfirmed`. In a re-review the question and verdicts are those of C14.
- Check, in the scratch repository: `find` reports the median defect on `bug` and returns the
  empty list on `clean`; `intent` with the criterion "median of an even-length list is the
  mean of the two middle values" answers `not met` on `bug`; `verify` confirms the median
  claim, returns `unconfirmed` for a false claim about correct code, and `pre-existing` for
  the base branch's defect; `grep -inE 'claude|codex|subagent|skill tool' roles/*.md` prints
  nothing.

### Step 4. SKILL.md

Numbered stages for the main session:

0. Find the skill folder (C1).
1. Arguments, read from what the user said: base branch (default: the repository's default
   branch), optional intent text or file, optional acceptance criteria file, optional `verify`
   record path, optional `--previous <run folder>`, optional `--settings <file>` (default
   `<skill folder>/settings.yaml`), optional `--vendor`, `--model`, `--effort`.
2. Preflight: inside a git repository; a merge base to the base branch exists; fix the head
   SHA. Empty diff with uncommitted changes: say that only committed changes are reviewed and
   stop. Empty diff otherwise: stop. With `--previous`: the folder exists, holds `report.md`
   and `findings.json` (a `failed` previous run has none: refuse), and its `round` is 1;
   otherwise refuse. Every stop in this stage happens before anything is written.
3. Settings: read the settings file, then the engines file and role it names. `engine` and
   `model` are required; `effort` is optional and, when absent, nothing is passed. `--vendor`
   and `--model` together replace the engines file; `--effort` is optional there too. Missing
   file or required value, or a model with no entry in `model_map`: say what is missing, ask
   the user, stop. Engine `codex`: say "Codex as reviewer is not supported yet" and stop.
4. Tier: decide from `tiers.md`; keep tier and reason for the report.
5. Parts: run the checks of `parts.md`; a missing part that this tier and diff need makes the
   status `incomplete` and is named in the report with its install command. Build the "tools
   you can use" line for the roles.
6. Packet: create the run folder; write `packet/diff.patch` (merge base to the fixed head),
   `packet/intent.md`, `packet/acceptance.md`, `packet/rules.md`
   (`git show <base>:REVIEW.md`, else `default-rules.md`), `packet/verify-summary.md`. Never
   copy commit messages or agent reports. With uncommitted changes in the working tree, make
   one worktree of the fixed head (as in C7) for the find and intent roles and note the fact
   in the report; otherwise they read the working tree.
7. Find (skipped in a re-review, see 13): start the tier's sources in parallel, each a new
   subagent with the settings' model and effort: `find.md`; `intent.md` when acceptance
   criteria exist (C12); `code-review` for yellow and red at the level and target of the
   settings (`<base>...<fixed sha>`), in the way step 0 found to work; for red also
   `security-review` and the read-only Codex call; `candidates-file` when switched on. A
   source switched off is listed as off. Raw output goes to `candidates/<source>.txt`. Time
   limit per C10.
8. Merge all sources into `candidates.json`; apply C5; drop what the `verify` summary already
   failed (`covered-by-verify`).
9. Verify: in the order and up to the limits of C6, per candidate make the worktree (C7) and
   start one new subagent with `verify.md`; remove the worktrees afterwards in every case.
   `pre-existing` results go to `dropped.json`. Time limit per C10.
10. Deduplicate the confirmed findings: same path, lines within 3, same defect by the claim's
    meaning; keep the one with the stronger evidence, record the other as `duplicate-of`.
11. Cap: keep at most 3 `low` (strongest evidence first); the rest are `over-low-cap`. Fill
    the outcomes in `candidates.json`.
12. Write `findings.json`, `dropped.json`, `report.md`; run `check_findings.py`; on an error
    fix the file once and re-run; on a second error rename it to `findings.invalid.json`,
    leave no `findings.json`, status `failed`.
13. Re-review (when `--previous` passed preflight): instead of stages 7 and 8, (a) verify each
    previous finding with the question and verdicts of C14; (b) run `find.md` once, verify its
    candidates as in stage 9, remove those that duplicate a previous finding by the rule of
    stage 10, and drop every new one that is not `high` as `below-high-in-re-review`. The new
    `findings.json` holds the `still-present` and `not-rechecked` previous findings and the
    new `high` ones; `report.md` has `round: 2` and the `resolved` list. Then stages 11, 12.
14. Failure rules: one source fails → drop it, `incomplete`; verifier fails → `verifier-failed`
    in `dropped.json` (in a re-review: `not-rechecked`, C14); every source fails → no
    `findings.json`, status `failed`; red without a working B → "no cross review",
    `incomplete`. Any stop before stage 12 leaves no `findings.json`.
15. Final message: status, counts by severity, the paths of the two files, missing parts.

- Check: the skill is under 240 lines; the README holds a table with one row per bullet of the
  spec's Decisions section and the place (stage, role file or reference file) that carries it,
  with no empty row; every `reason` value of `output-format.md` is produced by a named stage.

### Step 5. REVIEW.md template

- Short and narrow: what this repository treats as high, paths that need extra care, things
  never to report, about 30 lines, with the note that it is read from the base branch.
- Check: in the scratch repository the base branch's `REVIEW.md` reaches `packet/rules.md`,
  and on the branch `rules-edit` the edited text does not.

### Step 6. Use by path, no install

- `SKILL.md` gets valid skill front matter (`name: jreview`, `description`) and nothing else
  in it, so that the later install script can link the folder without editing files.
- Check: a session started in the scratch repository as in C13, told to follow
  `/Users/jun/Documents/jero-to-n/jun-harness/jreview/SKILL.md`, starts the review, finds
  `roles/`, `references/` and `bin/`, and runs `python3 <skill folder>/bin/check_findings.py`.

### Step 7. End-to-end runs

All runs happen as in C13, with `--settings <scratch settings copy>`; nothing is written under
`~/jflow` and the tracked `settings.yaml` is not edited for a run.

- A (`bug`, intent and one criterion, `candidates-file` holding one false claim, no `verify`
  record): `findings.json` has the median defect with a repro and the checker accepts it;
  `dropped.json` has the false claim as `unconfirmed`; the "acceptance criteria" section has
  the criterion as `not met`, confirmed; the "not checked" list is present; tier `green`;
  status is what this machine's parts give (`incomplete` naming the missing Python part). In
  the session record (`~/.claude/projects/<slug>/<session>.jsonl`), every subagent call
  carries the model that `model_map` gives.
- B (`clean`, no intent, no criteria): `findings` empty, report says "none" and
  `intent check: skipped`.
- C (settings pointing at an engines file that does not exist, no overrides): names the
  missing file, stops, nothing written.
- C2 (`engines-no-effort.yaml`): runs; `effort: none` in the report and no effort in the
  session record's subagent calls.
- D (`yellow`, with `fixtures/record-7.4-fail.json` as the `verify` record): tier `yellow`;
  `candidates.json` has at least one row from `code-review` and every row has an outcome;
  `packet/verify-summary.md` has only per-layer lines; the base branch's pre-existing defect
  is not in `findings.json`.
- E (`red`, settings copy with `codex_command` set to the absolute path of
  `tests/fake-codex/codex` and `codex-review` on): tier `red`; `candidates.json` has at least
  one row from `security-review`, all with outcomes; `sources failed` lists `codex-review`;
  "no cross review"; status `incomplete`; review still produced.
- E2 (`red`, `codex_command` set to a path that does not exist): `parts missing` names the
  Codex CLI with its install command; "no cross review"; `incomplete`.
- F0 (re-review of A on `bug`, nothing fixed): the finding is `still-present` and stays in
  `findings.json`; `round: 2`.
- F (re-review of A on `bug-fixed`): the finding is in the `resolved` list with evidence; no
  new `medium` or `low` in `findings.json`.
- G (`--previous <run F>`): refused in preflight; no new run folder.
- After every run: `git worktree list` shows no leftover worktree.
- Not shown by these runs, and said so in the README: a `complete` status (no run has all
  parts unless the Python language server and its plugin are installed first), and the
  install commands of `parts.md`, which are written but not executed.
- Check: all expectations hold. The run folders are copied to a folder outside this
  repository (it is public) and the README records only their status lines.

### Step 8. README.md

- Sections: what it is and how to call it by path (with the command and allowed-tools list of
  C13); the table of step 4 (spec decision → place); the overlap table (one row per `verify`
  layer 0-7: what `verify` settles, whether jreview overlaps, what jreview does instead);
  installed parts (from `parts.md`); the evaluation set; "Checked" (the probe results of step
  0 and the status lines of step 7); known limits (including: the built-in sources' inputs
  cannot be restricted; the safety limit of C6 against the design's `max_findings`); what the
  install script will have to do (section 5).
- The evaluation set section covers: how to collect 20-30 changes; how to plant a bug; labels;
  when a planted bug counts as found (same path, line within a stated range, same defect by
  meaning); scoring (recall on planted bugs, false findings per clean change); the rule for
  choosing the source mix and run amounts from `candidates.json`; running the same change
  several times to see how much deduplication, cap and tier vary; re-running the set when an
  installed skill changes version.
- Check: spec "Done when" items 4, 5 and 6 are each answered by a named section.

## 4. Done-when mapping

| Spec item | Shown by |
|---|---|
| 1. Files exist, skill can be called | Files: step 6. Called by path: step 6 check. Called as `/jreview` after install: not shown by this plan; it waits for the install script |
| 2. `findings.json` and report produced, checker accepts | Step 7, run A |
| 3. `findings.json` matches layer-7 format | Step 1 (the 7.8 fixture passes unchanged) and step 7 run A (a produced file passes the same checker) |
| 4. Overlap table | Step 8 |
| 5. Parts list, install, behaviour when missing | Step 8; step 2 check; step 7 runs A, E and E2 |
| 6. Evaluation set method and scoring | Step 8 |

## 5. Not in this plan

- The install script. It will have to: (a) make `tools/merge.py` accept
  `jun-harness/jreview/` (and `jverify/`); (b) place the folder as the skill `jreview` without
  `spec.md`, `plan.md`, review files and `tests/`; (c) keep `sync-from-vault.sh` from deleting
  the folder.
- Collecting the evaluation set and tuning run amounts with it.
- The Codex entry file and Codex as reviewer.
- Everything in the spec's "Out of scope".
- Fixing the Codex model setting and creating `~/jflow/setup/engines.yaml`; both are the
  user's.

## 6. Risks

- The build refusal and the sync deletion described at the top of this file.
- The main session may not follow a long skill exactly. Mitigation: numbered short stages, the
  checker for what code can enforce, `candidates.json` and the run folder showing what
  happened to every candidate, the step 4 table.
- Deduplication by a model is not repeatable. It runs after verification, so a wrong merge
  loses a duplicate, not an unverified candidate.
- A built-in source's output or arguments may change with a version. Raw output is kept, and
  a source whose output cannot be read is dropped as failed, not guessed at.
- A repro runs model-written code in a worktree on the host, outside a container. Only the one
  test or command the verifier wrote is run; the result is "self-checked", never a verdict.
- Background subagents may not be able to answer permission prompts (probe 4) or be stopped
  while waiting (probe 1); both have a fallback or a stated limit.
- Whether a subagent can use an installed language-server plugin, and whether it answers for
  files in a worktree, could not be checked: no plugin is installed. The roles work without.

## 7. Review findings and what was done

Round 1 (`plan-review.md`), handled in revision 2:

| Finding | Done |
|---|---|
| H1 own settings file | `settings.yaml`; stage 3; scratch `engines.yaml`; run C2 |
| M1 missing part and incomplete | `parts.md` "needed when"; stage 5; "tools you can use" line; C11 |
| M2 dedup and cap before verification | C6; stages 9-11 |
| M3 worktree removal, cleanup, dirty tree | C7; stages 2 and 6; "no leftover worktree" |
| M4 `codex review` sandbox | probe 3 and its outcome rule |
| M5 awaiting built-in skills | probes 1 and 2; level and target in settings; runs D and E |
| M6 rounds | C9; `round` in `report.md`; run G |
| M7 failed review keeps `findings.json` | stages 12 and 14 |
| M8 checks at the wrong step; drop path; scratch | step 0; step 4 check; step 3 and run A |
| M9 build refusal and sync deletion | notice at the top; sections 5 and 6 |
| L1-L7 | step 1; top of file; C1; C3; C5; C8 and C12; runs E, C10, step 7 check, section 4 |

Round 2 (`plan-review-2.md`), handled in revision 3:

| Finding | Done |
|---|---|
| R2-M1 no way to pass a settings copy; model and effort not observable | `--settings` (stage 1); `effort` line in the report; session-record checks in runs A and C2 |
| R2-M2 parts before tier; re-review refused too late | tier is stage 4, parts stage 5; `--previous` checked in preflight; branch at stage 13 |
| R2-M3 worktree location against C1; no probe | C7 location; C1 wording; probe 4 and its fallback |
| R2-M4 where probes and runs are started | C13; step 0 fixes the command |
| R2-M5 time limit cannot be measured | C10 |
| R2-M6 fake `codex` not first in `PATH` | `codex_command` in settings; runs E and E2 |
| R2-M7 re-review reads failure as resolved | C14; stage 13; `below-high-in-re-review`; run F0 |
| R2-M8 no source on confirmed findings; no place for a false candidate | `candidates.json`; `candidates-file` source; planted defects on `yellow` and `red` |
| R2-M9 pre-existing defects from built-in sources | merge-base question in `verify.md`; base-branch defect in scratch; run D |
| R2-M10 per-criterion intent results missing | "acceptance criteria" section of the report; absent-behaviour rule in `verify.md`; run A |
| R2-L1 finders read the working tree | fixed SHA as target; worktree for find and intent when the tree is dirty (stage 6) |
| R2-L2 `verify` record never exercised | fixtures; `verify-summary.md` shape and rule; runs A and D |
| R2-L3 content patterns of section 4.4 | C8 |
| R2-L4 `schema`, `expect_exit`, `cmd`; limit 30 against 20 | step 1; C6 starts at 20 |
| R2-L5 order over the limit; finder severity; parallel verifiers | C5; C6 |
| R2-L6 no `complete` run; tools unknown to subagents | stated in step 7; "tools you can use" line |
| R2-L7 shell checks, Python linter | step 0 and step 1 checks |
| R2-L8 `code-review` level in two places | only in `settings.yaml` |
| R2-L9 missing scratch material; intent-skipped run | branches `bug-fixed`, `rules-edit`; run B |
| R2-L10 evaluation set uses | step 8 |
| R2-L11 `security-review` arguments; prompt neutrality check; bans in all roles | probe 2; step 3 check; step 3 common rules |
