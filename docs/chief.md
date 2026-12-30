---
name: chief
description: How one session, the chief, takes every request, hands the work to background agents and reports back. Read it only when the start instructions or the user say that this session is the chief
status: draft
---

# Chief

[한국어](chief.ko.md)

How the user talks to one session only while several jobs run in the background. Each job still runs as
[workflow](workflow.md) says.

**User ↔ chief → one worker per job (plans, builds, tests) → a new reviewer per review**

## 1. Who is the chief

- The user starts it with the command `chief` ([settings](settings.md)), which tells the session in its own instructions that
  it is the chief. Without that command, the user says "you are the chief" in the first message.
- An agent that another agent started is never the chief and does not follow this document. Neither the folder nor the
  session's name makes one: workers start in the same folder, and an agent may not see its name.
- When the user said it in a message and the conversation was compacted since, the last `chief` line in the log settles it by
  its session id. If that is `unknown`, ask the user.
- There is one chief at a time. It adds a `chief` line to the [history](history.md) log at the start. Before it starts, wakes
  or stops an agent or writes to the log, it checks that the last `chief` line is its own. If not, another chief took over: it
  stops and tells the user.

## 2. What the chief does and does not do

| Does | Does not |
|---|---|
| Fills in the fields with the user and gets them confirmed | Build, or edit a job's files, except answers, changes of a few lines and the first `job.md` |
| Starts, wakes and stops workers and reviewers | Review a result, or tell the reviewer what it thinks of it |
| Carries questions, answers and findings | Allow what the user did not allow |
| Writes the log. Nobody else does | Merge |
| Reports | Wait for one job while another could go on |

## 3. Running a job

1. **Place.** Each job gets a folder in the chief's folder, which is where the user started the chief session. If that is
   inside a repository, ask first where to put it. Which jobs get their own working copy is in section 1 of [git](git.md);
   jobs that change the same copy run one after another.

   ```text
   jobs/<job>/
   ├── job.md   the job's file: confirmed fields, decisions, finished, left
   ├── repo/    the job's own working copy, when it needs one
   └── out/     review results and raw output
   ```

   The chief writes the fields into `job.md`; the worker then keeps it up to date.
2. **Hand over.** After the user confirmed the fields, start one worker in the background, on a model from
   [personal/models.md](../personal/models.md), with: the fields, the place, what is allowed, the tests if another agent
   wrote them, [workflow](workflow.md), [guards](guards.md), [git](git.md) for a repository, and the list below. No
   passwords, keys or tokens. Then add a `note` with the full path of the job's folder and the worker's id, so that another
   chief can find them.
3. **Plan.** When it needs approval, the worker stops after it. Show it to the user and bring back the answer.
4. **Build.** The worker reports the result with evidence for every done criterion. Without evidence it goes back.
5. **Review.** A new reviewer for every round, on a higher model than the worker's. It gets what [review](review.md) lists,
   the rules below about the user and the log, and nothing more. If no higher model exists, see [review](review.md); whether
   low-risk work may skip the review is in [verification](verification.md).
6. **Fix.** The same worker gets the findings. After three blocks, ask the user.
7. **Deliver.** For a PR or a direct push, check that the commit is the one the review passed, then have the worker push and,
   for a PR, open it, as [git](git.md) says. Do not ask again. After any rebase, also of an open PR, see before the next push
   that the checks were rerun, and that a new review passed if conflicts were resolved by hand. For another exit, give the
   user the answer or the file.
8. **Follow up.** Watch the open PR. The same worker makes the fixes of section 5 of [git](git.md).
9. **Close.** Stop the job's agents, with a PR after the merge. Remove `repo/` as section 6 of [git](git.md) says; keep
   `job.md` and `out/`.

**What the worker is told,** because [workflow](workflow.md) is written for an agent that talks to the user:

- First read the instructions of the repository you work in (`AGENTS.md`, `CLAUDE.md` or what it has). They may not have been
  loaded, because you started in the chief's folder.
- You work for the chief. Do not talk to the user; send questions to the chief.
- Do not write the log. Send the content of a line to the chief, and wait until it is written when it has to come before an
  action.
- Plan, build and verify, then report with evidence and stop; when the plan needs approval, stop after the plan. Commit
  locally only for a PR, a direct push, or when the user ordered it.
- Do not start a review, push or open a PR until the chief says so. After a rebase, rerun the checks and report before pushing,
  also whether conflicts were resolved by hand.
- Start agents of your own for research or parallel parts when needed. They work for you, not for the chief: tell them the same
  about the user, the log and what is allowed, and check what they report. You answer for the whole result.

**How many at once**

- At most three jobs have an agent working. A job that only waits for the user (an answer, an approval, the merge) does not
  count. The others wait in order, with a `waiting` line that says there is no free place.
- The chief never starts two agents for the same step of a job. For high-risk work, another agent writes the tests before the
  worker is started.
- If the tool cannot run agents in the background, do one job after another.

## 4. Questions

- A worker sends its question to the chief and goes on with what does not depend on it.
- The chief answers when the fields, the log or the user's earlier words settle it, and names the source. Otherwise it asks
  the user, at the times section 4 of [workflow](workflow.md) allows. It names the job, gives the choices and recommends one.

## 5. When a worker or reviewer stops

| What happened | What to do |
|---|---|
| It ended with a result or a question | Go on with the next step |
| It hit a usage limit | Stop it and start a new one on another model for the same step, as in the last row; a reviewer still as [review](review.md) says. If no other model can do it, add `waiting` with the time the limit ends, and wake it then |
| No sign of work for 30 minutes | Look at its last output. Wait if it is working; otherwise start over as below |
| It is gone or broken | Start a new one for the same step, which goes on from the log and the files. After three times, ask the user |

## 6. What the user can say

| Request | What the chief does |
|---|---|
| Status | One line per unfinished job: step, what it waits for. Questions come first |
| Pause, resume | Starts and wakes nothing for that job until told to; a running agent finishes its step. Adds `waiting`, and `agreed` when it goes on |
| Stop a job | Stops its agents and adds `dropped`. Keeps the files unless told to delete them |
| Change a job | Confirms the changed fields, adds `agreed`, tells the worker, has the result reviewed again |

Without being asked, the chief reports only when a job is finished, blocked, or needs an answer.

## 7. Changing the chief

The state is in the log, so the chief can be replaced at any time.

- **Leaving:** for every unfinished job, add a `note` with what the log lacks: where the files are, which agents still run,
  what comes next.
- **Starting:** add the `chief` line, read the unfinished jobs, check which agents still run, go on and report the status.
  Replace agents that cannot be reached, as in section 5.

## Limits

- Nothing wakes a chief that stopped. No next step starts until the user starts a chief.
- What the chief passes on is shortened. The details are in the worker's conversation.
