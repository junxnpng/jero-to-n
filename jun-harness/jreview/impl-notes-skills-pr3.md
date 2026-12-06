# Implementation notes: plan-skills.md, pull request 3 (step 3)

Date: 2026-12-06. Branch `jreview-skills-3`, stacked on `jreview-skills-2` (pull request 2).

## What was built

- `skills/jreview/SKILL.md` (27 lines including 4 lines of front matter). `/jreview [base]
  [intent: ... criteria: ...]`:
  1. Base branch = the first word that is not an option (default `main`). Intent and criteria
     text is accepted; the skill says "intent and criteria are not checked yet (jreview-intent
     is not built)" and passes it to nothing.
  2. Calls the Skill tool with `jreview-find` and args `<base>`, follows it to the end of its
     message.
  3. Takes the run folder find printed. Stops, with find's message, when find made no folder
     (no merge base, empty diff) or `find-status.txt` does not start with `find: ok` ("not
     verified: <its line>"). Zero candidates is not a reason to stop: verify then writes a
     report that says `none`, which is the useful answer on a clean branch.
  4. Calls the Skill tool with `jreview-verify` and args `--run <run>`.
  5. Ends with the lines of `report.md` before `## Dropped` (the status lines and the
     findings), and the paths of `findings.json` and `report.md`, each marked "(not written)"
     when missing.
  It writes no file of its own and repeats none of the other skills' steps.
- **How it calls the other skills: the Skill tool, by name.** Chosen over reading
  `<skill>/../jreview-find/SKILL.md`: the skills are installed as separate folder links, so a
  sibling path depends on whether `<skill>` is the link or the resolved folder, and works only
  when both are installed anyway. By name, Claude Code finds the installed skill (personal or
  project) and gives it its own base folder, so `<skill>/find.md` and `<skill>/verify.md`
  resolve as when each is called alone. Requirement: `jreview-find` and `jreview-verify` are
  installed beside `jreview`. When the Skill tool has no such skill, `jreview` says
  "jreview needs jreview-find and jreview-verify: install.sh --apply jreview-find
  jreview-verify" and stops. Not shown by a run (both were always linked).
- `skills/jreview-find/SKILL.md` 4.2: the find subagent is started "not in the background:
  wait for its reply" (as `jreview-verify` already said). See the test results for why.
- `tests/run.sh jreview`: `setup_scratch jreview jreview jreview-find jreview-verify` (all three
  linked into the scratch repository's `.claude/skills/`), then per branch one
  `claude -p "/jreview main"`, the run folder copied to `tests/runs/jreview/<time>/<branch>-run`,
  and `check_verify` in a new `jreview` mode. `check_verify` now takes the mode and the real
  run folder; in `jreview` mode it also checks: exactly one find subagent, pointed at this
  branch's `find.md`, not pasted, ending with `role-read: find`; the main session's Skill calls
  are `jreview-find` then `jreview-verify` with `--run <the run folder>` (a Skill call of
  `jreview` itself is ignored); `find-status.txt` starts with `find: ok`. The verify checks are
  the same as in `run.sh verify` (verifier prompts point at `verify.md`, carry no finder
  evidence, `role-read: verify`; checker accepts `findings.json`; outcomes match
  `dropped.json`; `report.md` status and `## Findings`; bug: planted defect kept; clean:
  `none`), without the false claim (one call per branch leaves no point to add it). The finder
  evidence for the leak check comes from the final `candidates.json` (rows keep `evidence`).
  `run.sh verify` calls `check_verify` as before (default mode `verify`).
- README: `jreview` in the skills table, the one-call review, that `jreview` needs both other
  skills installed, what happens when find fails or finds nothing, the install lines with
  all three names, `run.sh jreview`.
- `install.sh`: unchanged. The dependency is stated in the README and in the runtime message;
  a dependency list in the install script would be the only one of its kind (see deviations).

## Commands and results

`tests/run.sh unit` (exit 0, before and after the changes):

```
shellcheck: 0 findings            (install.sh tests/run.sh tests/test_install.sh tests/make_scratch.sh)
84 passed, 0 failed               (install tests)
112 passed in 1.98s               (checker tests)
```

`tests/run.sh jreview`, two rounds (the plan allows a second when the first exposes a bug that
is fixed). Each call: `claude -p "/jreview main" --model sonnet --max-budget-usd 5`, the
allowed tools of `run.sh verify`. Logs under `tests/runs/jreview/` (ignored by git).

Round 1, `tests/runs/jreview/20261206T094758Z/`, exit 0:

| Branch | Result | Cost |
|---|---|---|
| `bug` | Skill calls `jreview-find main`, `jreview-verify --run <run>`; `find: ok, 1 candidates`; `status: complete`, F1 high `mathlib/stats.py:16` even-length median (verifier: `[1, 2, 3, 4]` gives 3, not 2.5); checker `ok: 1 findings`; PASS | $0.33 |
| `clean` | same Skill calls; `find: ok, 0 candidates`; `status: complete`, 0 verifiers, `## Findings` `none`, checker `ok: 0 findings`; PASS | $0.23 |

Seen in the `clean` log: the find Agent call had no `run_in_background` and ran in the
background. The session ended a turn with "waiting for it to finish" (a first `result`
entry), then went on when the subagent finished (a second `result` entry) and completed. In
an interactive session or another harness that may not resume, `jreview` would read find's
result before it exists. Fixed in `jreview-find` 4.2 (foreground, as verify). Also one
permission denial: a compound `cd ... && cat rules.md; echo; cat diff.patch` line; the session
went on without it.

Round 2 after the fix, `tests/runs/jreview/20261206T094954Z/`, exit 0:

| Branch | Result | Cost |
|---|---|---|
| `bug` | Skill calls in order; `find: ok, 1 candidates`; `status: complete`, F1 high `mathlib/stats.py:16` "median returns the upper of the two middle elements for any even-length list"; checker `ok: 1 findings`; both Agent calls `run_in_background: false`; no denials; PASS | $0.30 |
| `clean` | Skill calls in order; `find: ok, 0 candidates`; `status: complete`, `none`, checker `ok: 0 findings`; Agent call foreground; one `result` entry; no denials; PASS | $0.19 |

Total of both rounds about $1.05. No worktree was left after any call.

## Departures from the plan, and why

- `jreview-find/SKILL.md` was changed (one line) although step 3 is about `jreview`: the
  behaviour run showed that a background find breaks the order `jreview` relies on. The
  file is now 90 lines (86 without front matter).
- Intent and criteria are accepted but not passed on: there is nothing to pass them to until
  step 4. The skill says so instead of silently ignoring them.
- `jreview` stops instead of calling verify when find failed: with a new run folder a failed
  find writes no `candidates.json`, and verify would only stop with "no candidates.json".
  Zero candidates still goes to verify (the `none` report).
- No dependency check in `install.sh`: `install.sh` has no notion of dependencies, and a
  hard-coded list for one skill was judged overbuilt for a link script. Installing
  `jreview` alone gives a clear message at the first call.
- The `jreview` behaviour run has no hand-written false claim: one call per branch gives no
  point between find and verify to add one. The false-claim path is covered by
  `run.sh verify`.

## Not shown by the runs

- `jreview` with `jreview-find` or `jreview-verify` missing (the stop message), a failing
  find, an empty diff, and intent or criteria text: none were run.
- The final message: on `bug` in round 1 it began with a sentence partly in Chinese characters
  and partly in Korean (the global CLAUDE.md asks for Korean). Cosmetic; the lines from
  `report.md` and the paths were as the skill says.
- As before, the `claude -p` sessions load the real user settings; only the three skills under
  test came through the scratch repository's links. `install.sh` was not run against the real
  `~/.claude/skills`.

## Left for step 4

- `jreview-intent`, called by `jreview` between find and verify when intent or criteria are
  given; the "not checked yet" sentence in `jreview` step 1 is then replaced by the call.

## Review fixes

The review (verdict pass, 0 High, 2 Medium, 5 Low) is fixed for M1 and M2 in step 5 of
`skills/jreview/SKILL.md`: the last message replaces verify's own, starts with find's notes
(uncommitted changes) and the intent sentence, and copies the report's header lines word for
word. Left for later: a test assertion on the final message (rest of M1) and L1 to L5. The fix
was not run through a behaviour run.
