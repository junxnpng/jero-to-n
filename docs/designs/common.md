# Shared parts

[한국어](common.ko.md) · [Shared requirements](requirements.md)

These parts are the same whichever design is chosen. The designs differ in three things only: who decides what is next, what the
gate looks at, and who builds the implementation.

## 1. Words

| Word | Meaning |
|---|---|
| Card | The role instructions a session gets at its start. One md file |
| Turn | One run of a tool from start to end. The next turn can continue the same conversation |
| Front desk | The conversation the user talks to. It is a chief that has read the chief card, in any tool. It takes care of requests and briefings |
| Result | One submitted plan, set of checks or commit. Pinned by its hash |
| Gate | Code that looks at conditions where a result passes over. There are two: submit and exit |
| Event | A record that something needs handling: a turn ended, a question, an answer, a change on the PR, a usage limit that ended |
| Round limit, usage limit | The first is a count from R4, the second is the usage a tool's company allows |
| Boundary | The paths to touch, the new dependencies and the things not to do that the plan names. They are in `checks.json`, and code looks at the paths |

## 2. Folders

```
~/jflow/ledger.jsonl            the record of every job
~/jflow/archive/                records of jobs closed more than 30 days ago
~/jflow/policy.json             decide / ask per kind of decision, working hours, notify command, time limits (personal settings)
~/jflow/learning.md             repeated mistakes and things the user said twice (R20)
~/jflow/tools/<tool>.json       tool file (section 11)
~/jflow/jobs/<job>/
  request.md                    the request
  plan.md, checks.json          the plan, and the part of it that code reads (section 3)
  repo/                         where work works
  repo-test/                    where test works. A git worktree of repo/, so there is one clone
  check/                        where code runs the checks. Also a worktree
  turns/007-review/             what that turn was given (in.md) and gave back (out.json)
```

- Test and work have separate folders because two sessions in one folder can commit or delete each other's files. There is
  still one commit at the end.
- For a research job, code makes a git repository with one empty commit and keeps the document there. Pinning and comparing
  then work the same way as for code.
- The push address of `repo/` is blocked. Only `exit`, which is code, sends anything out. This does not stop a push to an
  address typed in full. It is there to prevent mistakes.

## 3. What a role leaves

Plan, test, work and review sessions leave files only. They do not write to the ledger, call jflow commands or commit. So they
can work the same way inside a sandbox, and no record can be forgotten.

| Role | `out.json` | Files |
|---|---|---|
| plan | Questions | `plan.md`, `checks.json` (criteria, way of checking, commands, setup command, check paths, result expected before the work, boundary) |
| test | Questions | Check files in `repo-test/` |
| work | Evidence per criterion, commit message, questions, a reply per comment | Changes in `repo/` |
| review | A verdict per `inspect` criterion, blocking findings (which of the four in R12, where, evidence), other remarks | None |

- A turn that ends with a question is not a submission. The half-done change stays as it is and waits for the answer.
- Code writes the approval. It is approved when there is no blocking finding and every `inspect` criterion is `pass`; otherwise
  it is `changes`.
- When the format is wrong, the role is told what is wrong and gets one more try. If that is wrong too, it counts as a dead turn.

## 4. Submit

When a turn ends without a question, code does the following outside the sandbox, in this order.

1. **Look at the conditions.** Test needs an approved plan. Work needs an approved plan and submitted checks. If they are not
   there yet, the submission is **on hold**, not failed. It goes on when the condition is met, so starting early is allowed (R3).
2. **Same plan?** A submission is tied to the hash of the plan that the turn was given. If the approved plan is a different one,
   the submission is not processed; the role gets the new plan and one more turn.
3. **Make the commit.** When test's check files are submitted, code also puts them into `repo/`, so work can run them itself. All
   changes in `repo/` become one commit. If work changed a check file, test changed something outside the check paths, or
   conflict markers are left, the role is told the file names and has to do it again. A change outside the paths to touch is not
   refused; it goes to the review as "change outside the plan".
4. **Run the checks.** Code checks the commit out in `check/` and runs the setup command (installing dependencies) and the `run`
   checks. The folder is kept, so installing is fast from the second time on. A check that passes its time limit is a `fail`. A
   failed setup is not the fault of the result, so it goes to chief.
5. **Record.** `submitted` when everything passes, otherwise `submit.failed` with the failing output.

- "Has to do it again" and "gets one more turn" mean that code records the reason as an event. Calling the role again is up to what
  drives the job: chief in designs 1 and 5, the runner in 2, the implementation in 4.
- **Run before the work** (R10): when test submits, code runs the checks once in `check/` on the state before the work plus the
  check files. If the result differs from what `checks.json` expects, for example a check of new behaviour that already passes,
  the review is told. For a job without test, this run happens when the plan is approved.
- **When checks are submitted again**, code makes the commit again with the new check files and repeats from step 4.
- **Steps skipped at registration.** For a job without a plan, the front desk writes the criteria of the request into
  `checks.json`, and that counts as the approved plan. When the test is skipped, or no criterion is `run`, work does not wait for
  submitted checks.
- Check commands run outside the sandbox, because installing dependencies needs the network. Code written by a role therefore
  runs with the user's rights. It is the same risk as running the tests of a change someone else sent.

## 5. Review

- Code starts a new session every time, so a session never reviews what it made.
- Review gets a copy of the result, the plan, the check results, the results from before the work and the evidence per criterion.
  From the second round on it also gets the earlier findings and what changed. As it only has a copy, nothing it touches reaches
  the result.
- One work review looks at the commit and the checks together. There is no separate review of the checks.

## 6. When the plan changes

The plan session is resumed to change it; chief does not edit it. A changed plan is a new plan, and only the changed part is
reviewed again. This is not "sending back" in the sense of R4 and does not use up that one time. Work may go on meanwhile. When
the new plan is approved, work brings its change in line with it (section 4, step 2), and test submits again if criteria or
ways of checking changed.

**While it is being changed, there is no approved plan.** That lasts from the moment plan is called again after an approval, or
`plan.returned` is written, until the next approval. Submissions that end meanwhile are on hold, and nothing goes out. If the result is
identical to the letter, the earlier approval is valid again.

## 7. How round limits are counted

| Limit | What counts as one | What does not count |
|---|---|---|
| 4 reviews | One review session on a plan or on a commit. An approval starts the count again | A turn repeated because of its format |
| 3 failed submissions in a row | A submission where at least one `run` check failed. A pass starts the count again | On hold, told to do it again, failed setup, a failure of a turn that work ended before it had the check files |
| 1 return to the plan | Going back to the plan because a limit was reached. The other counts start again after it | Changing the plan as in section 6 |
| 2 restarts | A turn that died or passed its time limit. A turn that reaches its end starts the count again | Usage limit, tool outage, the computer being off |
| 2 CI fixes | Sending out again because CI failed. A passing CI starts the count again | A failure that chief recorded as `decided` not to be caused by the result |

Code counts all of this from the ledger, and code writes the record when a limit is reached: `plan.returned` for work reviews and failed
submissions, `job.stopped` for the others and for a second return. A job without a plan has nothing to go back to, so it stops. A stopped
job goes on when there is a `decided` by the user.

**Tool outage.** When two turns in a row die within a minute of starting, the cause is taken to be the tool and not the turn (service
down, login expired, a usage limit that was not recognised). Code tries again every 15 minutes and notifies the user after an
hour.

## 8. Exit, and after the PR

`exit` is used both for sending out the first time and for updating the PR. One of these must be true:

- It is exactly the approved commit. That means: it was submitted under the plan that is approved now, and the work review approved this
  very commit. When the plan changes, an approval under the earlier plan no longer counts.
- It is the **same change** as the approved commit, and the `run` checks passed again. Same change means: identical, to the
  letter, to what comes out when the old commit is replayed mechanically on the new base. A job without any `run` check cannot
  use this and is reviewed again.

Once the PR is open, code looks at it every 5 minutes with `gh` and records what changed as `pr.event`. In the table, code does by itself only
what is written as "code"; calling work is up to what drives the job.

| What happened | What is done |
|---|---|
| CI failed | Work is resumed with the log. Submit, review and `exit` again. A check that cannot be run locally is confirmed by CI after the push |
| A comment | Code checks that its author has write access. Work fixes or writes a reply per comment, and code posts the reply. A request that changes the done criteria becomes a question |
| Conflict with the base, or the repository requires an up-to-date base | Code first makes a commit that is a rebase and nothing else. If it is the same change and `run` passes, code sends it out at once. On a conflict, work fixes the files, code continues, and it is reviewed again |
| Merged or closed | The job is closed |
| Nothing changed for 7 days (not counting jflow's own pushes) | The job is stopped and the user is told |

- A base that moved ahead is not by itself a reason to rebase. In a busy repository that would never end.
- A rebase is not mixed with other fixes, because then nobody can tell whether it is the same change.
- The exit `file` copies the approved document to its place, and `none` leaves the result in the job folder. Both close the job.

## 9. Touching things outside

When chief has to touch something outside the job folder, it does not do it itself but hands in three things: the kind of
decision, the script to run and the script that undoes it. Code goes through these from the top.

1. If it is under "allowed" in the request, run it. No undo script is needed.
2. If its kind is visible to others, or there is no undo script, or `policy.json` says `ask` for its kind, do not run it. Turn it
   into a question that shows the script.
3. Otherwise run it and record `decided`.

The start is written down before the script runs. If it was cut off, so that there is a start and no end, it is not run again but becomes a
question.

A decision that stays inside the job, such as a new dependency, has no script; only its kind is looked at. Running scripts comes in
v3. In v2 everything outside becomes a question.

## 10. How the user is reached

- A question stops only the session that waits for its answer. In working hours code calls the notify command in `policy.json`;
  otherwise the question waits for the briefing.
- A `user` criterion is asked in working hours. Without an answer, or outside working hours, it stays `not checked` and the job goes
  out. Lowering another criterion to `user` changes the criterion and is always `ask`.
- `brief` makes the five groups of R19 from the ledger. An open job goes under "stopped" when it has none of these: a running turn,
  a question waiting, a turn waiting for a usage limit or outage to end, an open PR without new events. That way a job that died
  quietly is not missed.
- The front desk records what the user says as `answer` or `decided`. This is also where something said for the second time is
  noticed.

## 11. Tool file

One data file per tool. It holds: the start command, the resume command, the pattern that finds the session name, the pattern that
recognises a usage limit, the folders and network each role may use, and the time limit of a turn. For a tool that cannot
resume, a new turn that reads the earlier `turns/` first takes its place.

- **Usage limit.** If the time it ends can be read, wait until then; if not, try again every 15 minutes. When the pattern does not
  match, the outage rule in section 7 catches it, so the waiting works either way.
- **Changing the tool.** Only when the user says so, the front desk does it with `move <job> <tool>` and records `decided`. Later turns are
  new sessions of the new tool that read the earlier `turns/` first.
- **Dead turns.** A turn runs as a process group and the whole group is ended when it passes its time limit. Its exit code is left
  in a file, and whether it is alive is judged from the process number together with the command line. So a starter that died and
  came back does not start the same turn twice, and does not end somebody else's process that got the same number after a reboot.

## 12. Records

Code writes every line and adds a number and the time. What roles and chief say is copied in by code.

| Record | Must hold |
|---|---|
| `job.added` | The whole request, kind, skipped steps, tool, version of the rules the job runs under |
| `session.started`, `session.ended` | Role, round, tool, session name, process, the plan it was given. At the end, why it ended |
| `submitted`, `submit.failed` | The result, outcome per criterion, the last part of the failing output |
| `review.done` | The result it looked at, whether it is approved, blocking findings |
| `plan.returned` | The limit that was reached |
| `question`, `answer` | Number, to whom, text |
| `decided` | Who, kind, what and why, how to undo it |
| `exited`, `pr.event` | What went out and where; what changed on the PR |
| `job.stopped`, `job.closed` | Reason |

## 13. Size

In the earlier implementation (branch `jflow-any-engine`) the part without nodes and statistics was 1,293 lines. It had no work after
the PR, no run before the work and no usage limits. Some of it goes away because roles no longer write to the ledger, but it is
wiser not to expect less.

| Part | Estimate | When |
|---|---|---|
| Writing and checking the ledger | 150 lines | v2 |
| Making a job, folders, checking the request | 150 lines | v2 |
| Submit, checks, exit | 350 lines | v2 |
| Running turns, tool files, usage limits and outages | 400 lines | v2 |
| `status`, `brief` | 100 lines | v2 |
| After the PR | 180 lines | v3 |
| Touching things outside, archiving old records | 70 lines | v3 |
| Total | 1,400 lines (1,150 up to v2) | |

Python standard library only. Unit tests and cards are not counted. From the earlier implementation come the ledger writing, the
way to tell whether a turn is alive, and the format of the tool file.

## 14. Requirements that all five meet in the same way

The marks are explained at the end of the [shared requirements](requirements.md). In design 4 the implementation starts the turns, so
R11 is "partly" there.

| Requirement | How | Mark |
|---|---|---|
| R6, R8 | A job with an empty field is not registered. Skipping the work review is refused. Asking back is done by the front desk | Code; asking back is card |
| R7, R16, R20 | In the cards of the front desk and chief. R20 is collected in `learning.md` | Card |
| R9, R10 | Section 4 | Code. The `inspect` verdict is the model's |
| R11 | Sections 4, 5, 6 and 8 | Code |
| R12 | A finding blocks only when it names one of the four. Whether it names the right one depends on the model | Partly |
| R13, R18, R19 | Section 10 | Code. Copying in the user's answer is card |
| R15, R17 | Section 9. It cannot stop a chief that touches things directly without a script. Check commands run outside the sandbox | Partly |
| R22 | jflow has no code that merges. A session merging on its own is stopped only by hooks and cards | Partly |
| R24 | There is no scheduled job | Code |
| R26 | The list in `guards` goes into the cards and hooks. In a tool without hooks there is only the card | Partly |
