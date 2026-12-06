# Implementation notes: step 5a-1, the Claude Code built-in reviewers

Branch `jreview-skills-5a1`, from `origin/main` (steps 0-4, 6a, 6b, the trim and 5b merged).
Codex (`codex review`) is 5a-2 and not part of this step.

## Built

- `skills/jreview-sources/SKILL.md` (56 lines): `/jreview-sources --run <folder> [--settings
  <file>] [--deadline <unix s>]`. Records the `sources:` settings line, runs `bin/sources.py
  check`, then for each reviewer marked `ready`, in the order `code-review`, `security-review`:
  deadline check, Skill-listing check (not installed), one relay subagent, reply saved word for
  word to `candidates/<name>.txt`, `bin/sources.py add`. Missing or failed reviewers become
  `not run: <reason>` through `bin/sources.py not-run`; nothing stops the review.
- `skills/jreview-sources/bin/sources.py` (Python 3.9, stdlib): `check` (run folder, head,
  `origin/HEAD`), `add` (reply -> rows, status line), `not-run`. One writer of
  `sources-status.txt` (one line per reviewer: `ok, <N> candidates (<M> pre-existing
  dropped)` / `ok, <N> candidates` / `not run: <reason>`) and of the new `candidates.json` rows
  (exactly `candidate`, `source`, `path`, `line`, `order_severity`, `claim`, `evidence`,
  `outcome: null`; ids after the highest `C<n>`). Mapping: `important` -> medium, `nit` -> low,
  `pre_existing` -> not added (counted), other/none -> medium; `High/Medium/Low` ->
  high/medium/low. Claim = text before `Fix:` (code-review) or `<title>: <description>`
  (security-review); the rest is `evidence`, which verify never passes to a verifier.
  Repo-rooted (`/mathlib/...`) and absolute in-repo paths are made relative.
- `read_settings.py`: new stage `sources` (all four copies the same; unit test covers them).
- `skills/jreview/SKILL.md` (52 -> 58 lines): new step 5 after intent, before verify: on a
  grade starting with `yellow` or `red` call `jreview-sources --run <run> <opts>`; else say
  "sources: skipped (grade <g>)"; not installed: "sources: not run: install.sh --apply
  jreview-sources"; never stops the review.
- `skills/jreview-verify/SKILL.md` (130 -> 131 lines): with `--grade`, `report.md` gets
  `sources: <lines of sources-status.txt joined by "; ">` after `grade:` (no file: `skipped
  (grade green|not graded)`, or `not run` for yellow/red). Followed 5b: verify writes the line,
  `jreview` writes no file; here verify copies a file the sources stage wrote instead of a new
  argument, so `--grade` stays the last argument.
- `tests/test_sources.py` (24 tests), wired into `tests/run.sh unit`; `tests/run.sh sources`
  (`check_sources` plus a `jreview+sources` mode and a `red` kind in `check_verify`).
- `install.sh --list` shows `jreview-sources` with no change (it lists every `skills/*/SKILL.md`).
- README (table, new section "Built-in reviewers", install lines, tests), `plan-skills.md` 5a-1.

## How the built-ins are invoked (probe, Claude Code 2.1.337)

One `claude -p --model sonnet` probe in a scratch repository on `red` (cost $0.20, 0
permission denials, 32 s): the main session started two general-purpose subagents, each told
to call the Skill tool and reply with the result unchanged.

- `code-review`, args `low <merge base sha>...<head sha>`: ran as "forked execution" (9 s),
  replied `Followed REVIEW.md from the default branch at <sha>.` then lines `path:line —
  important — text ... Fix: ...`. The skill text in the binary also defines a JSON output
  contract (`file`, `line`, `summary`, `failure_scenario`, `severity`), so the parser accepts a
  JSON list too. In the behaviour run it wrote repo-rooted paths (`/mathlib/auth/token.py`).
- `security-review`, no args: ran inline in the subagent (13 s). Its prompt pre-runs `git
  status`, `git diff --name-only origin/HEAD...`, `git log origin/HEAD...`, `git diff
  origin/HEAD...`: it reviews the checked-out `HEAD` against the merge base with
  `origin/HEAD`, committed changes only, and takes no base. Output: `# Vuln <n>: <title>:
  \`path:line\`` blocks with `* Severity: High` and `Description`, `Exploit Scenario`,
  `Recommendation` bullets.

Limits and the choice made:

- Neither reviewer takes a repository path; both run in the session's working folder and read
  the checked-out files, and a subagent cannot be given another working folder. So both run
  only when `HEAD` is the run's head; otherwise `not run: HEAD is <x>, not the run's head <y>`.
  (Running them in a worktree at the head is not possible from a skill.)
- `security-review` cannot be pointed at a base: it runs only when `origin/HEAD` exists and its
  merge base with `HEAD` is the run's merge base; otherwise `not run` with the reason.
- `code-review` with an explicit range diffs committed changes, but it may read uncommitted
  edits in the working tree (find already notes uncommitted changes).
- The built-ins read whatever they want (`REVIEW.md`, `CLAUDE.md`, commit messages); only the
  verifier is held to the input rules, and it judges each claim alone.
- Level `low` for code-review on both yellow and red (v1 used medium on red); it found the
  planted defect at low in the probe and the run.

## Tests

| Command | Result | Cost | Denials |
|---|---|---|---|
| `tests/run.sh unit` | exit 0: shellcheck 0 findings; install 84 passed; python 272 passed (incl. 24 `test_sources.py`, 4 new settings cases) | - | - |
| probe (`claude -p`, sonnet, red) | both reviewers returned their result through a relay subagent | $0.20 | 0 |
| `JREVIEW_PROJECT_ONLY=1 tests/run.sh sources`, `tests/runs/sources/20261206T130310Z/` | exit 0, every check PASS | $0.84 | 0 |

The behaviour run (`/jreview main` on `red`): grade `red (sensitive.auth:
mathlib/auth/__init__.py)` (the jverify-grade on main reruns under `python3.12`, so no
fallback needed); Skill calls find, jverify-grade, jreview-sources `--run <folder>
--deadline`, verify `--run <folder> --deadline --grade red (...)`. `sources-status.txt`:
`code-review: ok, 2 candidates (0 pre-existing dropped)`, `security-review: ok, 1 candidate`.
Rows C2, C3 (code-review, medium) and C4 (security-review, high) had the right shape; all four
candidates (C1 from find) were confirmed high (F1-F4, all on `mathlib/auth/token.py:19-20`),
checker `ok: 4 findings`, status `complete`, `report.md` has the `sources:` line, 4 verifiers,
none got finder or source evidence, no worktree left.

The run showed one defect: the code-review rows carried `/mathlib/auth/token.py` (verify's
findings had the right relative path). Fixed in `sources.py` with a unit test, and
`check_sources` now rejects a path starting with `/`; not rerun (parser-only fix, unit-tested).

Permission: my own ad-hoc check of `sources.py` on the probe replies (a chained command ending
in `rm -r` of a scratch folder) was denied; not retried. The unit tests use the same formats.

## Not done / open

- Codex (5a-2).
- The fallback in `run_sources` (green or not graded: find, sources, verify by hand) was not
  exercised: the grade came out red.
- `not run` paths (not installed, HEAD moved, no `origin/HEAD`, time limit) are unit-tested in
  `sources.py` only, not in a behaviour run.
- Four findings for one defect: find, code-review and security-review each described it in
  other words, and verify's dedup only merges identical claim text. Better merging is a later
  step.
- A reviewer that did not run does not make the report `incomplete`; it is only shown on the
  `sources:` line.

## Deviations

- Sources run after intent, not right after the grade, so ids keep the v1 order find, intent,
  code-review, security-review.
- The `sources:` line comes from a file verify copies (`sources-status.txt`), not a new verify
  argument.
- Every non-ok outcome is `not run: <reason>` (no separate `failed`).
