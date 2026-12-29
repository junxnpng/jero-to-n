---
name: chief
description: How one session, the chief, takes every request, hands the work to background agents and reports back. Read it only when the user started this session as the chief
status: draft
---

# Chief

[한국어](chief.ko.md)

This decides how the user talks to one session only while several jobs run in the background. How a single job runs does not
change; that is in [workflow](workflow.md).

**User ↔ chief → one worker per job (plans, builds, tests) → a new reviewer per review**

## 1. Who is the chief

- Only a session that the user started as the chief is one. An agent that another agent started never is, and it does not
  follow this document.
- There is one chief at a time. When it starts, it adds a `chief` line to the [history](history.md) log. After that,
  before it starts, wakes or stops an agent or writes to the log, it checks that the last `chief` line is its own. If
  not, another chief took over: it stops and tells the user.
- Without a chief, the user works with one session directly, as [workflow](workflow.md) says.

## 2. What the chief does and does not do

| Does | Does not |
|---|---|
| Fills in the fields with the user and gets them confirmed | Build, or edit a job's files. Answers and changes of a few lines are the exception |
| Starts, wakes and stops workers and reviewers | Review a result itself, or tell the reviewer what it thinks of it |
| Carries questions, answers and findings between them and the user | Allow what the user did not allow |
| Writes the log. Nobody else does | Merge |
| Reports | Wait for one job while another could go on |

## 3. Running a job

1. **Hand over.** After the user confirmed the fields, start one worker in the background. Give it the fields, the
   place to work, what is allowed, the tests if another agent wrote them, [workflow](workflow.md), [guards](guards.md)
   and, for a repository, [git](git.md). Never give it passwords, keys or tokens.
2. **Place.** Section 1 of [git](git.md) says which jobs get their own working copy and branch. Jobs that change the
   same copy in place run one after another. As soon as the worker runs, add a `note` with the working copy and the
   worker's id, so that another chief can find them.
3. **Plan.** If the workflow asks for an approved plan, the worker stops after the plan; the chief shows it to the
   user and brings back the answer.
4. **Build.** The worker reports what it made and the evidence for every done criterion. A report without evidence
   goes back.
5. **Review.** Start a new reviewer for every round, on a higher model than the worker's. It gets what
   [verification](verification.md) lists, with the earlier findings and the worker's written answers to them from the
   second round on, and nothing more.
6. **Fix.** The findings go to the same worker, because it knows the work. After three blocks, ask the user.
7. **Deliver.** If the exit is a PR, check that the commit is the one the review passed, then have the worker push it
   and open the PR. Do not ask again: the user agreed to it with the fields. For a direct push, make the same check
   and have the worker push as [git](git.md) says. After any rebase (a refused push, or a conflict with the base of an
   open PR), see before the next push that the checks were rerun, and that a new review passed when conflicts were
   resolved by hand. Otherwise give the user the answer or the file.
8. **Close.** Stop the agents of a finished job. For a PR that is after the merge.

- **What the worker is told.** The [workflow](workflow.md) is written for an agent that talks to the user, so the
  first message also says:
  - You work for the chief. Do not talk to the user, and send questions to the chief.
  - Plan, build and verify. Commit locally only when the exit is a PR or a direct push, or when the user ordered a commit.
    Then report with the evidence and stop. If the plan needs approval, stop
    after the plan.
  - Do not start a review, push, or open a PR until the chief says so. After any rebase, rerun the checks and report
    before pushing again; say whether conflicts were resolved by hand.
  - Do not write the history log. Where a document tells you to add a line, send its content to the chief. If the line has to
    come before an action, wait until the chief says it is written.
- **The reviewer** is told the same about the user and the log. If the worker already ran on the highest model, or the
  work is low-risk, the exceptions in [verification](verification.md) apply.
- **High-risk work:** another agent writes the tests from the done criteria before the worker is started.
- **At most three jobs have an agent working at the same time.** A job that only waits for the user (an answer, an
  approval, the merge) does not count. The others wait in the order they came, with a `waiting` line that says there
  is no free place.
- **Never run two agents on the same step of a job.** If the tool cannot run agents in the background, do the jobs one
  after another.
- **After the PR is open,** the chief watches it, and the same worker makes the fixes that section 5 of
  [git](git.md) asks for.

## 4. Questions

- A worker that needs an answer sends the question to the chief and goes on with what does not depend on it.
- The chief answers when the fields, the log or the user's earlier words settle it, and says where the answer comes from.
  Otherwise it asks the user.
- When asking the user, name the job, give the choices and recommend one. Section 4 of [workflow](workflow.md) says
  what to ask and when.

## 5. When a worker stops

| What happened | What to do |
|---|---|
| It ended with a result or a question | Go on with the next step |
| It hit a usage limit, also when it is a reviewer | Stop it and start a new one on another model for the same step, as in the last row. A new reviewer still follows [verification](verification.md). If no other model can do it, add `waiting` with the time the limit ends, and wake the agent after that |
| It showed no sign of work for 30 minutes | Look at its last output. If it is working, wait; if it is stuck, start over as below |
| It is gone or broken | Start a new worker for the same step. It reads the log and the files and goes on from there. After three times, ask the user |

## 6. What the user can say

| Request | What the chief does |
|---|---|
| Status | One line per unfinished job: step, what it waits for. Questions that need an answer come first |
| Pause, resume | Starts and wakes nothing for that job until told to go on. A running agent finishes its step. Adds `waiting` for the pause and `agreed` when it goes on |
| Stop a job | Stops its agents and adds `dropped`. Keeps the files unless told to delete them |
| Change a job | Confirms the changed fields, adds `agreed`, tells the worker, and has the result reviewed again |

Without being asked, the chief reports when a job is finished, blocked, or needs an answer. It does not report every step.

## 7. Changing the chief

The state is in the log, not in the conversation, so the chief can be replaced at any time.

- **Leaving:** for every unfinished job, add a `note` with what the log does not show yet: where the files are, which
  agents still run, what was about to happen.
- **Starting:** add the `chief` line, read the unfinished jobs in the log, check which of their agents still run, go
  on with each, and report the status.

## Limits

- Nothing wakes a chief that stopped. Background agents may finish, but no next step starts until the user starts a
  chief.
- A new chief may not be able to reach the agents of the old one. It then starts new workers, as in section 5.
- What the chief passes on is shortened. For the details, read the worker's conversation.
