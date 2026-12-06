# Implementation notes: plan-skills.md, step 6b (re-review, `--previous`)

Date: 2026-12-06. Branch `jreview-skills-6b`, stacked on `jreview-skills-6a` (settings and the
time limit, under review in parallel). The edits stay in `jreview-verify`, `jreview`'s step 1
and 5, and new files, so a rebase onto a changed 6a touches few lines.

## What was built

- **Owner: `jreview-verify --previous <run folder>`.** Re-review is a verify concern (it
  checks findings and writes the report), so no new skill: a `jreview-recheck` skill would
  have needed its own run-folder checks and a hand-over file that verify reads anyway.
  `jreview-find` and `jreview-intent` are unchanged: in round 2 they run as usual on the new
  head; verify applies the round-2 rule to their candidates.
- `bin/check_previous.py <previous> <run>` (standard library only; 21 unit tests in
  `tests/test_check_previous.py`, part of `run.sh unit`) decides whether a folder can be the
  previous round: a folder other than the run itself; `packet/meta.txt` with one `head: <sha>`;
  `report.md` whose first line is `status: complete` or `status: incomplete` (a failed or
  unfinished verify is refused); no `round: ` line other than `round: 1` ("at most 2 rounds");
  a `findings.json` that `check_findings.py` accepts. It prints `previous:`, `previous head:`,
  `previous findings:` or one line saying what is wrong. Verify runs it in step 1, before it
  writes anything or starts a subagent.
- `recheck.md`, a new role file in `jreview-verify` (the v1 `mode: re-review` part of
  `roles/verify.md`, without repro): one verifier per earlier finding answers
  `still-present`, `resolved` or `not-rechecked`, with `line` at the new head, evidence, and
  `role-read: recheck`. A separate file instead of a mode in `verify.md` keeps `verify.md`
  unchanged and lets the skill check the role-read line per kind.
- What the recheck verifier gets (the fairness decision): the finding's `path`, `line` and
  `claim` as kept, the earlier head SHA (so it can `git show <previous head>:<path>` to find
  code that moved; reading history, `git log` or diffs between commits stays forbidden), a
  worktree of the new head, and the rules. Never the earlier severity, finder or verifier
  evidence, report, verifier replies, commit messages or the diff of the fix: the verifier must
  judge the claim against the code alone, as in verify. `still-present` and `resolved` need a
  cited `file:line`; anything else, a failed or invalid reply, or a recheck not sent by the
  deadline is `not-rechecked` (kept, status `incomplete`; never counted as fixed).
- `jreview-verify/SKILL.md`: `--previous` in step 1 (check), the cleanup of an unfinished run
  also removes `rechecked.json`, a step 3b (rechecks run in the same batches of up to 5 as the
  candidates and before them; then new candidates are dropped as
  `duplicate-of:<F id>` when they repeat a kept earlier finding at the same path, or
  `below-high-in-re-review` when confirmed below `high`), step 5 (`findings.json` = still-present
  and not-rechecked earlier findings with their ids, then new ones numbered after the highest
  earlier `F<n>`), step 6 (`round: 2`, `previous: <folder>`, `## Previous findings` before
  `## Dropped`, so `jreview` prints it). `rechecked.json` records each earlier finding with its
  outcome, evidence and line.
- `jreview/SKILL.md`: `--previous <folder>` is passed, as an absolute path, to verify only.
- `findings.json` keeps its format (`id`, `path`, `line`, `severity`, `claim`, `repro`), so
  `check_findings.py` is unchanged: ids need only be unique, and the outcome of each earlier
  finding lives in `rechecked.json` and the report.
- `tests/run.sh rereview` (three `claude -p` calls) and a fix to the log reading of the
  behaviour checks (below). README section "Re-review: `--previous`"; plan step 6b marked built.

`SKILL.md` lengths: verify 127 lines (was 98), jreview 39 (was 37); find and intent unchanged.

## Commands and results

`tests/run.sh unit` (exit 0): shellcheck 0 findings; install tests 84 passed; python tests 167
passed (checker 112, `check_previous.py` 21, settings reader 34).

`JREVIEW_PROJECT_ONLY=1 tests/run.sh rereview`, main session `--model sonnet`:

| Run | Call | Result | Cost |
|---|---|---|---|
| 1 (`20261206T111448Z`) | round 1, `/jreview main` on `bug` | F1 high `mathlib/stats.py:16` kept, `status: complete`; **FAIL** on "subagent never wrote role-read" although `candidates/find.txt` and `verifiers/C1.txt` end with it: the current `claude -p` stream carries a subagent's final reply only as the Agent call's tool_result, which the checks did not read. Test bug, fixed (commit "read a subagent's reply from the Agent tool_result too", in `check_verify`, `check_intent` and the new check); the run stopped there | $0.37 |
| 2 (`20261206T111639Z`) | round 1, `/jreview main` on `bug` | F1 high kept; `complete`; PASS | $0.36 |
| 2 | round 2, `/jreview main --previous <round 1>` on `bug-fixed` | verify got `--previous <round 1>` (find did not); one recheck verifier, pointed at this checkout's `recheck.md`, with `previous head: <round 1 head>`, no earlier evidence, ending `role-read: recheck`; `rechecked.json`: F1 `resolved` (evidence `mathlib/stats.py:15-19`, line 19); find found nothing new; `findings.json` empty, checker `ok: 0 findings`; report `status: complete`, `round: 2`, `previous: <round 1>`, `## Previous findings` with `F1 resolved high ...`; PASS | $0.37 |
| 2 | `/jreview-verify --run <hand-made folder> --previous <round 2>` | stopped with "at most 2 rounds", no Agent call, nothing written in the folder; PASS (but see below: the script itself was not run) | $0.11 |

Total $1.20 (run 1 $0.37, run 2 $0.83). Run 2 exit 0.

Permission denials (not retried, the sessions went on): round 1 six and round 2 five, all
compound shell lines (`A=...; ...`, `$(...)`, appends to `.git/info/exclude`), as in 6a. In the
refusal call all five were compound lines; four of them contained `check_previous.py ...; echo
rc=$?`, so **`check_previous.py` never ran in the refusal case**: the session read the earlier
`report.md` itself, saw `round: 2`, and stopped, saying so. The outcome is right, but this run
does not show the script stopping a session. In round 2 the script ran (a plain `python3 ...`
line) and its result was used.

## Deviations, and why

- v1 also refused a previous folder that another run's `report.md` already names in
  `previous:`. Dropped: rerunning round 2 from the same round 1 (say after a failed round 2)
  is still two rounds, and the check would read every run folder of the repository.
- No repro and no merge-base check in the recheck (step 7 is not built); the v1 rule "a
  resolved finding found again goes back to still-present" is dropped: a new candidate that
  repeats a resolved finding is verified like any other and kept only at `high`.
- The duplicate rule (a new candidate repeating a kept earlier finding) compares claim text and
  path, done by the session; lines are not compared, they belong to different heads. It is
  the one judgment the verify session makes itself, on claim text only, not on code.
- Intent runs in round 2 (v1 skipped it): the plan asks for new findings from find and intent
  at `high` only, and `jreview` passing `--previous` to verify alone keeps find and intent
  unchanged.
- Through `/jreview`, a bad `--previous` is found at the verify stage, after find (and intent)
  have run; `jreview` checks nothing itself (it only orders the skills). The run folder is
  then left unverified and can be verified with a correct `--previous`.
- The previous finding keeps its earlier severity (the recheck verifier is not asked for one,
  so it is not handed the earlier severity either).
- `verify` `SKILL.md` is 127 lines, further over the 80-line target. The re-review text is
  about 25 lines; splitting it into a skill of its own would have cost more lines in total.

## Not shown by the runs

- A `still-present` or `not-rechecked` outcome, a new candidate dropped as
  `below-high-in-re-review` or `duplicate-of`, numbering of new findings after earlier ids,
  the deadline cutting rechecks, and a restart of an unfinished round 2: all text only.
- `check_previous.py` stopping a session (denied in the refusal call, see above; unit tests
  cover its refusals).
- `install.sh` and the real `~/.claude` were not touched.

## Open items

- Seen in both rounds (6a behaviour, not changed here): without `--settings`, verify did not
  add its `verify: model session, effort session` line to `packet/settings.txt`, so the
  report's `model:` line names only find. With `--settings` (the 6a run) it did. Worth a look
  in the 6a review.
- The skills could say "run each command alone (no `;`, `&&`, `$(...)`)" where a helper
  script is run, since compound lines are denied under `--setting-sources project,local`.
- `check_run` (the find-only check) still reads subagent text only from streamed subagent
  messages; `run.sh find` would hit the same false failure as run 1 here.

## Rebase onto 6a

Rebased with `git rebase --onto jreview-skills-6a 2419971 jreview-skills-6b` onto 6a after its
review fixes (head `72dd59b`). Conflicts and how they were resolved:

- `tests/run.sh` (twice): only the `usage()` line range (both sides grew the header); set to
  the merged header (`2,56p`). The rest merged: 6a's `claude_run` (auto permission mode, the
  rm/sudo deny list) is used by `run_rereview` as is.
- `skills/jreview-verify/SKILL.md`: 6a's structure kept (one-command-at-a-time sentence,
  1.3 = `read_settings.py --record <run> <file or -> verify`, 1.4 cleanup, 1.5 placeholder,
  M7 rule in 5.1, `time limit:` definitions, the "cannot be verified again" message) with
  6b's additions (`--previous` in 1.1, `check_previous.py` in 1.2, `rechecked.json` in the
  cleanup, 3b, `round: 2` / `previous:` lines, previous outcomes in the message). Made
  explicit while merging: recheck verifiers get `model` and `effort` from `<set>` like the
  verifiers; the deadline check before each batch marks unsent previous findings
  `not-rechecked` and `time limit: reached` counts them; zero candidates still runs 3b
  with `--previous`; 5.1 counts only candidate verifiers (rechecks do not make a run
  `failed`). 136 lines.
- `recheck.md`: its last line rule is now literal, as in 6a's H1: "exactly `role-read:
  recheck`" (folded into the replayed `--previous` commit).
- f47ed70 ("read a subagent's reply from the Agent tool_result too"): its hunks in
  `check_verify` and `check_intent` were identical to 6a's 5cfa162 and dropped by git; only
  the `check_rereview` hunk remains, so each check has one implementation.
- `skills/jreview/SKILL.md`, README, plan and these notes merged without conflict.

New commit: `check_rereview` gets 6a's M2 checks (no `model`/`effort` in an Agent call of the
main session; `packet/settings.txt` has the `find` and `verify` session lines) and checks
that `recheck.md` ends with the literal `role-read: recheck` instruction; README says recheck
verifiers use the same model and effort.

Results: `tests/run.sh unit` exit 0 (shellcheck 0 findings; install 84 passed; python 189
passed). `JREVIEW_PROJECT_ONLY=1 tests/run.sh rereview` once, `tests/runs/rereview/20261206T114624Z/`,
exit 0, every check PASS: round 1 F1 high kept ($0.35, 2 permission denials: `cd <repo> &&
git worktree remove ...` and `cd <repo> && python3 .../check_findings.py ...`, compound
lines; the session went on); round 2 on `bug-fixed` with 0 candidates still ran one recheck
verifier, F1 `resolved`, `status: complete`, `round: 2`, both session lines in `settings.txt`
($0.28, 0 denials); the third round was refused by `check_previous.py` itself this time
("at most 2 rounds: it is already a re-review (round: 2)"), no Agent call, nothing written
($0.08, 0 denials). Total $0.71.

Open items above, now settled by 6a: the missing `verify:` line without `--settings`
(`--record`), the one-command sentence, and `check_run` reading Agent tool_results.
