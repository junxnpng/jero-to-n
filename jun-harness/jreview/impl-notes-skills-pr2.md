# Implementation notes: plan-skills.md, pull request 2 (step 2)

Date: 2026-12-06. Branch `jreview-skills-2`, stacked on `jreview-skills-1` (pull request 1).

## What was built

- `skills/jreview-verify/SKILL.md` (83 lines including 4 lines of front matter) and
  `skills/jreview-verify/verify.md` (the role, 60 lines). `/jreview-verify --run <folder>`:
  - `--run` is required. The folder must exist and hold `packet/meta.txt` (base, merge base,
    head), `packet/rules.md` and a `candidates.json` that is a JSON list whose rows have
    `candidate`, `path`, `line`, `claim`; a folder that already has `report.md` is "already
    verified". Any of these wrong: a message naming it, no file written, no folder guessed.
  - Writes `report.md` as `status: failed (not finished)` first and replaces it last.
  - Drops exact duplicates (same path, same claim text, lines within 3; the lowest id is kept)
    as `dropped:duplicate-of:<id>`; orders by `order_severity`, then id; verifies the first 20,
    the rest `dropped:not-verified`.
  - One general-purpose subagent per candidate, at most 5 at a time, each in its own worktree
    `.jreview/worktrees/<run name>-<id>` at the fixed head. The prompt is a fixed template
    like find's: "Read the file `<skill>/verify.md` from its first line to its last and follow
    it.", then `claim: <path>:<line>: <claim>`, `repository: <worktree>`, `rules:` (the base
    branch rules, fenced). Never the row's `evidence`, `source`, `order_severity` or other
    candidates. The raw reply goes to `verifiers/<id>.txt`.
  - Outcome: no parsable JSON object, or no last line `role-read: verify` →
    `dropped:verifier-failed`; `unconfirmed`, or `confirmed` without a valid severity or
    without evidence naming a `file:line` → `dropped:unconfirmed`; else kept with the
    verifier's severity and line.
  - At most 3 `low` (lowest ids first), the rest `dropped:over-low-cap`.
  - Writes `findings.json` (`F1`... high, medium, low; `repro: null`), runs
    `python3 <skill>/bin/check_findings.py` on it (one fix, then `findings.invalid.json` and
    status `failed`), then `candidates.json` with every `outcome` filled, `dropped.json`, and
    `report.md` (`status`, `head`, `base`, counts, `checker:` line, `## Findings` or `none`,
    `## Dropped`).
- `verify.md`: v1 `roles/verify.md` without the repro, the merge-base check, the re-review
  mode, `kind` (no intent rows yet) and the tools line. Verdicts `confirmed | unconfirmed`;
  the severity definitions of find.md are written in it; it ends with the `role-read` line as
  find.md does.
- `bin/check_findings.py` moved with `git mv` to `skills/jreview-verify/bin/`, unchanged. Its
  tests stay in `tests/test_check_findings.py`; only the path of the checker changed.
- `tests/run.sh verify`. The claude call and the scratch setup of `run.sh find` became two
  shared functions (`claude_run`, `setup_scratch`); `find` behaves as before. `verify` links
  both skills into the scratch repository's `.claude/skills/`, and per branch runs
  `/jreview-find main`, then (on `bug`) appends a hand-written false claim "median raises
  IndexError for a one-element list." with an evidence marker string, then
  `/jreview-verify --run <folder>`. The check:
  - every Agent prompt of the main session points at a `verify.md` that resolves to this
    branch's, does not paste it (`## What not to do`), and carries no finder evidence (neither
    any row's `evidence` text nor the marker);
  - every verifier subagent wrote `role-read: verify`;
  - the skill's own checker accepts `findings.json`;
  - every `candidates.json` row has a finding id or `dropped:<reason>` that matches
    `dropped.json`; the number of verified rows equals the number of Agent calls;
  - `report.md` starts with `status: complete` or `incomplete` and has `## Findings`;
  - `bug`: the planted defect is in `findings.json` and the false claim is in `dropped.json`
    as `unconfirmed`; `clean`: no findings and `## Findings` says `none`;
  - no worktree left after each call.
- `jreview-find`'s final message no longer says "once it exists" about verify.
- README: the new skill, the two-call review, install lines for both skills, `run.sh verify`,
  the checker's new place.

## Commands and results

`tests/run.sh unit` (exit 0):

```
shellcheck: 0 findings            (install.sh tests/run.sh tests/test_install.sh tests/make_scratch.sh)
84 passed, 0 failed               (install tests)
112 passed in 1.89s               (checker tests, from the new path)
```

`tests/run.sh verify` (exit 0), first round, no change to the skill text was needed. Logs and
run folders: `tests/runs/verify/20261206T093449Z/` (ignored by git; `<branch>-find.jsonl`,
`<branch>-verify.jsonl` the session logs, `*.result.txt` the final messages,
`<branch>-verify-before.json` the candidates as given to verify, `*-run/` the run folders).
Each call: `claude -p ... --model sonnet --max-budget-usd 5`, the allowed tools of `run.sh
find` plus `Bash(python3 *)` and `Bash(mv *)`.

| Branch | Call | Result | Cost |
|---|---|---|---|
| `bug` | find | `find: ok, 1 candidates`: C1 high `mathlib/stats.py:16` even-length median | $0.19 |
| `bug` | verify (C1 + false claim C2) | `status: complete`; F1 high `mathlib/stats.py:16` (evidence: lines 13-16, `[1, 2, 3, 4]` gives 3); C2 `dropped:unconfirmed` ("for `[5]`, line 16 reads `ordered[0]`, a valid index"); checker `ok: 1 findings`; 2 verifiers, both ended with `role-read: verify`, no evidence in their prompts; PASS | $0.29 |
| `clean` | find | `find: ok, 0 candidates` | $0.18 |
| `clean` | verify | `status: complete`; 0 verifiers; `findings.json` empty, checker `ok: 0 findings`, report `none`; PASS | $0.09 |

Total $0.75. One permission denial in the `bug` verify run: a compound line
`R=$PWD/... && python3 - <<EOF ...` that wrote `candidates.json` and `dropped.json` in one go
(it starts with an assignment, so `Bash(python3 *)` does not match it). The session then wrote
the same files with the Write tool; the files are as the skill says.

## Departures from the plan, and why

- The verifier also gets the base branch rules (`packet/rules.md`), not only the claim and
  read access: the rules decide the severity ("High in this repository"), as in v1. They come
  from the base branch, not from the finder, so independence is kept.
- `verify.md` has no merge-base question, so verify no longer drops pre-existing defects; only
  find's ban on them remains. The plan drops the merge-base part until step 7.
- The verifier reads a worktree of the fixed head rather than `<repo>`, as find does, so an
  uncommitted change or another run folder cannot leak in.
- Dedup is exact before verification only (plan); v1's dedup of confirmed findings by meaning
  is not done.
- One verify per run folder: a folder with `report.md` is refused. Rows already carrying an
  outcome are not treated specially.
- `report.md` is shorter than v1's (no tier, sources, engine, model, intent lines; those come
  with later steps).
- `SKILL.md` is 83 lines with the front matter (plan: at most about 80).
- `run.sh find` now also allows `Bash(python3 *)` and `Bash(mv *)` (shared call).
- The checker's tests did not move into the skill folder: `tests/` holds every test, and the
  skill folder holds only what the installed skill uses.

## Not shown by the runs

- A failing verifier, a reply without a JSON block or without `role-read`, more than 5 or more
  than 20 candidates, duplicates, the low cap, a checker failure and `findings.invalid.json`,
  and a missing or bad `--run` folder: none occur on the scratch branches.
- Parallel verifiers: the `bug` run had two candidates; whether they ran in one batch was not
  checked.
- As in pull request 1, the `claude -p` sessions load the real user settings (CLAUDE.md,
  plugins); only the skills under test came through the scratch repository's links. Final
  messages were partly in Korean because of the global CLAUDE.md.
- `install.sh` was not run against the real `~/.claude/skills`.
- `tests/run.sh find` was not rerun (its functions were refactored; shellcheck passes). The
  find calls inside `run.sh verify` use the same code and passed.

## Left for later steps

- Step 3 (`jreview`): one call that runs find, then verify, with one run folder.
- Intent rows (`source: intent`, `kind` in verify.md, always `high`) come with step 4.
- Repro and the merge-base check (step 7).

## Review fixes

The review (verdict pass, 0 High, 4 Medium, 10 Low) is fixed for M1 to M3 in `SKILL.md`:

- M1: a candidate is kept only on a `confirmed` verdict with a valid severity and `file:line`
  evidence; any other verdict is `dropped:unconfirmed`.
- M2: a run folder whose `report.md` still says `status: failed (not finished)` is cleaned and
  verified again instead of refused as "already verified".
- M3: when every verifier failed, no `findings.json` is written and the status is `failed`; an
  incomplete run reports `none confirmed (<N> not checked)` instead of `none`.

Left for later: M4 (the evidence-leak check in `run.sh verify` compares substrings, not the
exact prompt template) and L1 to L10. These fixes were not run through a behaviour run.
