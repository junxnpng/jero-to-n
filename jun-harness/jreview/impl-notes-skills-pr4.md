# Implementation notes: plan-skills.md, pull request 4 (step 4)

Date: 2026-12-06. Branch `jreview-skills-4`, stacked on `jreview-skills-3` (pull request 3).

## What was built

- `skills/jreview-intent/SKILL.md` (98 lines including 4 lines of front matter and the 13-line
  "Default rules" block) and `skills/jreview-intent/intent.md` (the role, 68 lines).
  `/jreview-intent [base] [--run <folder>] intent: <text or file> criteria: <text or file>`:
  - `intent:` and `criteria:` come last; each value is text, or the path of a file (absolute or
    relative to the repository) whose contents are used.
  - No intent and no criteria: says "intent check skipped: no intent or criteria" and stops; with
    `--run` it also writes `intent-status.txt` as `intent: skipped: no intent or criteria`.
    Nothing is added.
  - Criteria: numbered lines keep their numbers (a line without a number belongs to the one
    above); otherwise each non-empty line is one criterion. Intent without criteria: the one
    criterion is "The change does what the intent says."
  - Fixes the change and makes or reuses the run folder exactly as `jreview-find` does
    (`packet/meta.txt`, `diff.patch`, `rules.md` from the base branch or the same default
    rules), so either skill can start a run folder and the other add to it with `--run`. With
    `--run` it refuses a folder that already has `report.md` (candidates added after verify
    would never be verified) or a finished intent check (`intent: ok`).
  - Writes `packet/intent.md` and `packet/acceptance.md` (criteria as `<n>. <text>`).
  - One general-purpose subagent in a worktree of the fixed head, in the foreground, with the
    same fixed prompt template as find and verify: "Read the file `<skill>/intent.md` from its
    first line to its last and follow it.", then `repository:`, and `rules:`, `intent:`,
    `criteria:`, `diff:` each in a fenced block. Raw reply in `candidates/intent.txt`.
  - Failure (no JSON list, no `role-read: intent`, a criterion with no row or two, a bad
    verdict, a non-met row without `path` or `line`): nothing appended, `intent: failed: ...`.
  - Each `not met` or `unclear` row becomes one candidate `{"candidate": "C<n>", "source":
    "intent", path, line, "order_severity": "high", claim, evidence, "outcome": null}`, ids
    going on from the highest `C<n>` already in `candidates.json` (so no collision with find,
    in either order). The claim is built by the skill: `Acceptance criterion <n> not met:
    "<criterion from packet/acceptance.md>". <case>` (`may not be met (unclear from the code)`
    for `unclear`); the criterion text never comes from the reply (v1 rule).
  - `intent-status.txt`: `intent: ok, <N> candidates (<M> criteria)` or `intent: failed: ...`.
- `intent.md`: v1 `roles/intent.md` reshaped to the find/verify form (inputs given with the
  request, the `role-read` last line, no tools line, no verify summary). Verdicts `met | not
  met | unclear`; the subagent gives `case` and `evidence`, not the claim. New sentence: a
  criterion is about the code at the head as a whole, so a failing case counts even when the
  merge base failed the same way (the intent-gap case; find rightly ignores it as
  pre-existing).
- `skills/jreview/SKILL.md` (33 lines): step 1 no longer says "not checked yet"; new step 4
  calls the Skill tool with `jreview-intent` and `--run <run>` plus the intent and criteria
  text as given, only when intent or criteria were given; verify is step 5; the final message
  starts with the `intent-status.txt` line (or "intent not checked"). When `jreview-intent` is
  missing it says "intent not checked: install.sh --apply jreview-intent" and goes on; an
  intent failure does not stop the review. The header says `jreview-intent` is needed only
  when intent or criteria are given. Steps 2, 3 and the old step 4/5 bodies are unchanged.
- `tests/run.sh intent` (see below). `check_verify` gains the mode `jreview+intent` (one find
  and one intent subagent, each pointed at this branch's role file, not pasted, ending with its
  `role-read` line; Skill calls find, intent, verify, the last two with `--run <the run
  folder>`) and the kinds `intent` and `bug-fixed`. A new `check_intent` checks a
  `jreview-intent` session alone. `claude_run` takes extra arguments from `CLAUDE_EXTRA`
  (empty for the other kinds; `--add-dir <scratch folder>` for `intent`, since the intent and
  criteria files lie beside the scratch repository).
- README: the new skill, how `jreview` calls it, that it must be installed when intent or
  criteria are given, install lines with all four names, `run.sh intent`.

## Commands and results

`tests/run.sh unit` (exit 0):

```
shellcheck: 0 findings            (install.sh tests/run.sh tests/test_install.sh tests/make_scratch.sh)
84 passed, 0 failed               (install tests)
112 passed in 2.07s               (checker tests)
```

`tests/run.sh intent` (exit 0), one round, no change to the skill text was needed. Logs and
run folders: `tests/runs/intent/20261206T095716Z/` (ignored by git). Each call: `claude -p ...
--model sonnet --max-budget-usd 5`, the allowed tools of `run.sh verify`, plus `--add-dir
<scratch folder>`.

Path chosen for `intent-gap`: `/jreview-intent` alone, then `/jreview-verify --run <folder>`
(the cheaper path: no find subagent). It proves that the unmet criterion reaches
`findings.json`, and also that `jreview-intent` alone leaves a run folder that verify
continues. For `bug-fixed` the one command `/jreview` with intent and criteria as text was
used instead of intent alone: it costs one find subagent more, but it is the only run that
exercises the new `jreview` step 4 and `jreview-intent --run` on a folder find made.

| Branch | Call | Result | Cost |
|---|---|---|---|
| `intent-gap` | `/jreview-intent main intent: <intent-truncate.md> criteria: <acceptance-truncate.md>` | `intent: ok, 1 candidates (1 criteria)`; criterion 1 `not met`; C1 intent `mathlib/textutil.py:8` "Acceptance criterion 1 not met: "truncate never returns a string longer than limit, whatever ellipsis is given." truncate('hello world', 5) returns 'hello...' (8 chars) ..."; one subagent, foreground, read `intent.md` through the scratch link (this branch's file), ended with `role-read: intent`; files read via `--add-dir`; PASS | $0.22 |
| `intent-gap` | `/jreview-verify --run <folder>` | `status: complete`; F1 high `mathlib/textutil.py:8` from C1 (source intent); checker `ok: 1 findings`; the verifier got no intent evidence; PASS | $0.19 |
| `bug-fixed` | `/jreview main intent: <text> criteria: 1. The median ...` | Skill calls `jreview-find main`, `jreview-intent --run <run> intent: ... criteria: ...`, `jreview-verify --run <run>`; `find: ok, 0 candidates`; intent criterion 1 `met` (`mathlib/stats.py:19`), `intent: ok, 0 candidates (1 criteria)`; `status: complete`, 0 verifiers, checker `ok: 0 findings`; both subagents foreground; PASS | $0.31 |

Total $0.72. No permission denials, no worktree left after any call, one `result` entry per
session.

## Departures from the plan, and why

- `SKILL.md` is 98 lines (94 without front matter; plan: at most about 80). It repeats the
  default rules of `jreview-find` (13 lines): a run folder started by intent must hold the
  same `rules.md` find would write, because find with `--run` keeps an existing `rules.md`,
  and a skill must not read a file outside its own folder (plan, "Done when" 3; and
  `<skill>/../jreview-find` depends on how the skills are installed, see PR 3 notes). The two
  copies must be kept the same by hand.
- "Unclear" criteria also become candidates (plan: "unmet or unclear"); v1 kept only `not
  met`. The verifier decides; an unclear one most likely ends `dropped:unconfirmed`.
- Intent rows get `order_severity: high`, so they are verified first (v1 put intent rows
  first). The verifier's severity is kept; v1 forced intent findings to `high`. `verify.md`
  and `jreview-verify` are unchanged: no `kind` line for intent rows (the run shows the
  verifier handles the criterion claim as it is).
- Intent without criteria is checked as one criterion "The change does what the intent says."
  (v1 skipped the check without criteria). `jreview` calls intent when intent or criteria are
  given, so intent alone must do something.
- `jreview-intent` refuses a `--run` folder that already has `report.md` or a finished intent
  check (not in the plan; prevents unverified or doubled candidates).
- `jreview`: a missing `jreview-intent` does not stop the review (missing find or verify
  still does): the defect review is still useful, and the message gives the install line.
- `run.sh intent` uses three `claude -p` calls (plan: two to three), and `--add-dir` for the
  intent and criteria files.

## Not shown by the runs

- The skipped path (no intent and no criteria), intent without criteria, `unclear` verdicts,
  more than one criterion, an intent failure, a missing `jreview-intent` under `jreview`, a
  `--run` folder with `report.md` or a finished intent check, `jreview-intent` before
  `jreview-find --run` (id order the other way round).
- `jreview` with intent on a branch where find also finds something (ids of both sources in
  one file): on `bug-fixed` find found nothing.
- `report.md` (written by verify) has no line on the intent check; only `jreview`'s final
  message and `intent-status.txt` show it.
- Final messages were partly in Korean because of the global CLAUDE.md, as before. The
  `claude -p` sessions load the real user settings; only the skills under test came through
  the scratch repository's links. `install.sh` was not run against the real
  `~/.claude/skills`.
- `tests/run.sh jreview` was not rerun (its check now uses a regex for the `--run` argument
  instead of string replacement; the `jreview+intent` run uses the same code and passed).

## Open items

- An `intent check:` line in `report.md` (needs a change to `jreview-verify`).
- Whether `verify.md` should know that a claim is an acceptance criterion (v1 `kind`), if
  verifiers start dropping criterion claims as "not a defect".
- Keeping the two copies of the default rules the same (a unit test could compare them).

## Review fixes

The review (verdict pass, 0 High, 4 Medium, 9 Low) is fixed for M1 to M3:

- M1: `intent.md` and `verify.md` say a criterion claim is judged on the head as a whole; a
  "report only added defects" rule does not drop it.
- M2: intent without criteria copies the intent text into its one criterion, so the verifier
  can judge it.
- M3: a value that looks like a file path but is no readable file stops the intent check with
  "intent check failed: cannot read <value>".

Left for later: M4 (the `jreview+intent` test does not check that the criteria text reached
intent, and no run mixes find and intent candidates), L1 to L9. The behaviour run predates the
rebase onto the step 3 fix and these review fixes; neither was run through a behaviour run.
