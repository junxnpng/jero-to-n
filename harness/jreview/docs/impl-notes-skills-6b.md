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

## Review fixes

Review: `review-skills-6b/review.md` (verdict pass, 4 Medium, 14 Low). All four Medium and
four one-line Lows fixed; the other Lows stay open (below).

- **M2** (resolved, then found again). 3b: a candidate kept in 3.4 that names the same defect
  at the same `path` as any previous finding is `dropped:duplicate-of:<fid>` at any severity;
  a `resolved` `<fid>` becomes `still-present` again with its id and severity and this
  verifier's line and evidence. `rechecked.json` is written last, after this rule. README says so.
- **M3** (wrong folder). `check_previous.py` refuses a previous head that is not a commit of
  this repository (`git -C <run> cat-file -e <sha>^{commit}`) and a `base:` other than this
  run's; it prints `previous head: <sha> (ancestor | not an ancestor)` (`git merge-base
  --is-ancestor`), not refusing a non-ancestor (rebase). The report copies that line whole.
  `recheck.md`: when `git show <previous head>:<path>` fails, the answer is `not-rechecked`.
- **M4** (round limit). A previous folder with `rechecked.json`, or with a round line other
  than 1 or a `previous:`/`previous head:` line before the first `## ` of its report, is round
  2; the lines are matched loosely (`^\W*round\W*:`, case ignored), and lines after the first
  `## ` are not read. README: a round-1 folder can be reused (to redo a failed round 2), but
  after a finished round 2 that forgets the first round 2's new findings.
- **M1** (behaviour coverage). `run.sh rereview` has a fourth call, between round 1 and round
  2: a hand-made run folder on the unchanged `bug` head (from round 1's packet) with C1, the
  planted defect in other words, and C2, a false claim (one-element `IndexError`), verified
  with `/jreview-verify --run <folder> --previous <round 1>` (no find stage, so deterministic).
  Asserted: one recheck verifier per earlier finding; F1 `still-present`; `findings.json` holds
  F1 with its id, path, severity and claim and no new finding; C1 `dropped:duplicate-of:F1`;
  C2 `dropped:unconfirmed`; `rechecked.json` rows with exactly the 3b keys and the earlier
  line; report `round: 2`, `previous head: <sha> (ancestor)`, `F1 still-present` row.
- **L1** `rechecked.json` rows: exactly `id`, `path`, `line`, `severity`, `claim` (as they
  were), `outcome`, `evidence`, `new_line`; `findings.json` uses `new_line` when set; the
  `## Previous findings` row prints the earlier line.
- **L3** the recheck outcome is the `verdict` only when exactly `still-present` or `resolved`.
- **L8** of the previous folder the session reads only `findings.json`, `packet/meta.txt` and
  the first lines of `report.md`.
- **L14** 1.2: print the script's line and stop; never suggest running without `--previous`.
  `check_refused` now fails on such a suggestion.
- **L11** unit tests: `test_check_previous.py` 21 -> 40 tests (git fixture with an ancestor and
  a side commit; relative paths, a file, a symlink to the run folder, a symlinked previous,
  two head lines, CRLF, round-line variants, `rechecked.json`, `previous:` lines, a body
  `round: 2` after `## ` accepted, missing commit, other base, not an ancestor).
- `SKILL.md`: 136 -> 139 lines; reflowed ragged paragraphs and shortened 3b and the final
  message to absorb most of the additions. The exception is recorded in `plan-skills.md`
  Done-when 3 (L13).

### Commands and results

`tests/run.sh unit` exit 0: shellcheck 0 findings; install 84 passed; python 208 passed.

`JREVIEW_PROJECT_ONLY=1 tests/run.sh rereview`, twice (the first exposed a skill bug):

| Run | Call | Result | Cost | Denials |
|---|---|---|---|---|
| 1 `20261206T120347Z` | round 1 on `bug` | F1 high kept, PASS | $0.35 | 0 |
| 1 | same-head round 2 | F1 still-present, C1 duplicate-of:F1, C2 unconfirmed, rows exact; **FAIL**: report wrote `previous head: <sha>` without `(ancestor)` (the script printed it; the skill pointed the report at `<prev head>`, the bare sha) | $0.33 | 0 |
| 1 | round 2 on `bug-fixed` | F1 resolved, PASS (same missing ancestry, not yet asserted) | $0.33 | 0 |
| 1 | refused round 3 | refused by the script ("it has a rechecked.json"), PASS; but the result still suggested running without `--previous` | $0.08 | 0 |
| 2 `20261206T120817Z` | round 1 on `bug` | PASS | $0.34 | 0 |
| 2 | same-head round 2 | PASS, report `previous head: <sha> (ancestor)` | $0.30 | 0 |
| 2 | round 2 on `bug-fixed` | PASS, with the ancestry line | $0.28 | 0 |
| 2 | refused round 3 | refused correctly, no suggestion; **FAIL** of the new check, a false positive on "I didn't run without `--previous`" | $0.09 | 0 |

Total $2.11 (run 1 $1.09, run 2 $1.02). Fixes between and after: the report copies the
script's whole `previous head:` line (`<prev line>`) and 1.2 forbids suggesting a run without
`--previous` (after run 1); the refusal check matches a suggestion ("could/can/try/instead ...
without", or "run ... without" not after a negation), checked offline against the three kept
refusal results (the two earlier suggestions caught, run 2's refusal passes). Not rerun a
third time.

Seen in run 1, round 2: the `jreview` session passed `--deadline 0` to find (it started the
find Skill call in parallel with the `date` call that computes the deadline); find ran anyway
and verify got the real deadline. Not seen in run 2. This is `jreview/SKILL.md` (6a); not
changed here, worth one sentence there ("compute the deadline first, then call find").

### Left open

L2 (antecedent of "their", now partly reworded in 5.1), L4 (order of 3b against step 3 in one
sentence), L5 (report details with `--previous`), L6 (slow round 2 ending `failed`; README
note), L7 (renamed file keeps the old path), L9 (`check_refused` does not assert
`packet/settings.txt`/`rechecked.json` absent or that the script ran), L10 (exact recheck
prompt check), L12 (`incomplete` round 1 loses unverified candidates; README note).
