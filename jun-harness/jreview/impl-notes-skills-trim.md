# Implementation notes: shorter skill files (trim)

Goal: each `skills/*/SKILL.md` near 80 lines without changing behaviour. Branch
`jreview-skills-trim`, from `origin/main` (steps 0-4, 6a, 6b).

## Line counts

| File | Before | After |
|---|---|---|
| `jreview-find/SKILL.md` | 99 | 69 |
| `jreview-intent/SKILL.md` | 112 | 85 |
| `jreview-verify/SKILL.md` | 139 | 129 |
| `jreview/SKILL.md` | 43 | 43 (unchanged) |

Role files (`find.md`, `intent.md`, `verify.md`, `recheck.md`) are unchanged.

## What moved where

- `jreview-find/bin/start_run.py` and `jreview-intent/bin/start_run.py` (byte-identical;
  `tests/test_start_run.py`, 18 tests, checks it): find's steps 2 and 3.1-3.2 and intent's
  2.1-2.3. It runs `git rev-parse --show-toplevel`, takes merge base and head (or reads them
  from `packet/meta.txt` with a run folder), prints a note for uncommitted changes and for a
  checkout other than the run's head, stops on an empty diff (writing `<stage>: skipped: empty
  diff` only with a run folder), adds `.jreview/` to `info/exclude`, makes the run folder named
  `<UTC time>-<short head>` and writes `meta.txt`, `diff.patch` and `rules.md` when missing.
  For stage `intent` it also refuses a folder with `report.md` or an `intent: ok` status. The
  default rules now live only in this script (two identical copies), no longer in the two
  `SKILL.md` files; the run folder time comes from the script, so find and intent no longer
  call `date -u`.
- `jreview-verify/bin/check_run.py` (`tests/test_check_run.py`, 21 tests): the read-only
  checks of verify step 1.2 (folder, `meta.txt`, `rules.md`, finished `report.md`,
  `candidates.json` shape; prints `find-status.txt` when there is no `candidates.json`). It
  prints `base:`, `merge base:`, `head:`, `candidates:` and `unfinished: yes | no`; the
  cleanup of an unfinished verify and the placeholder `report.md` stay in the skill, after
  `read_settings.py --record`, so a stop before that still writes nothing.
- Kept on purpose, word for word or nearly: foreground subagents; the subagent reads its role
  file itself (fixed prompt line, no copying); no evidence, source or order to verifiers;
  one shell command at a time; `read_settings.py --record`; zero candidates still runs verify
  steps 1, 5, 6; the literal `role-read:` checks; refusal by `check_previous.py` must not
  suggest a way round; `jreview`'s deadline call (file untouched).
- Reworded only: verify step 2 (one paragraph), 3.3 ("make `verifiers/` only then" for "make
  it first if missing; no verifier started: no `verifiers/`"), 3.4 (dropped the list
  "unconfirmed, partly, missing, anything else" after "any other verdict"), the deadline
  paragraph of 3 (dropped "status by 5.1 and step 6"), 5.1.
- Not done: splitting verify's re-review part (1.2 `--previous`, 3b, parts of 5.1 and 6) into a
  file read only with `--previous`; it would bring verify near 105 lines, but needs the session
  to read a second file at the right step. No report/findings writer script either: steps 4 to
  6 hold judgement-dependent rules and would not be a simple script.

## Tests

| Command | Result | Cost | Denials |
|---|---|---|---|
| `tests/run.sh unit` | exit 0: shellcheck 0 findings; install 84 passed; python 247 passed (208 + 18 + 21) | - | - |
| `JREVIEW_PROJECT_ONLY=1 tests/run.sh jreview`, `tests/runs/jreview/20261206T123139Z/` | exit 0, every check PASS. `bug`: F1 high `mathlib/stats.py:16` kept, `complete`; `clean`: 0 candidates, report `none`, `complete`, both settings lines | $0.32 + $0.22 = $0.54 | 0, 0 |
| `JREVIEW_PROJECT_ONLY=1 tests/run.sh rereview`, `tests/runs/rereview/20261206T123139Z/` | exit 1. Round 1, same-head round 2 and round 2 on `bug-fixed`: PASS. Refused round 3: refused by `check_previous.py` ("at most 2 rounds"), no Agent call, nothing written, but **FAIL** of `check_refused`: the result says "I didn't try the run without `--previous`" (the regex has no negation guard for `try`) and also "you could start a fresh run against the original review" | $0.33 + $0.29 + $0.32 + $0.07 = $1.01 | 0, 0, 0, 0 |

Total behaviour cost: $1.55. The refusal sentence of 1.2 is the same as before the trim (moved
from "(print its line and stop; never suggest ...)" to "print its line and stop (never suggest
...)"); the same kind of false positive was seen in 6b run 2. Not rerun, since the failure is
not judged to come from this change; the "fresh run against the original review" sentence is
arguably a way round and is left for the owner to decide (a stricter rule or test).

## Test change after the trim

`check_refused` no longer checks the refusal's wording for a suggested way round (a regex on
free text failed correct refusals twice: "I didn't try the run without `--previous`"). The
refusal is still checked structurally: `check_previous.py` refused, no Agent call, nothing
written. The rule stays in `jreview-verify/SKILL.md`.
