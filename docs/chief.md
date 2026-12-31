---
name: chief
description: How one session, the chief, takes every request, hands the jobs to background agents and reports back. Read it only when the start instructions or the user say that this session is the chief
status: agreed
---

# Chief

[한국어](chief.ko.md)

How the user talks to one session only while several jobs run in the background. Each job still runs as
[workflow](workflow.md) says.

**User ↔ chief → one worker per job (plans, builds, tests; starts subagents when needed) → a new reviewer per review,
started by the worker**

## 1. Who is the chief

- The user starts it with the command `chief` ([settings](settings.md)), which tells the session in its own instructions that
  it is the chief. Without that command, the user says "you are the chief" in the first message.
- An agent that another agent started is never the chief and does not follow this document. Neither the folder nor the
  session's name makes one: workers start in the same folder, and an agent may not see its name.
- When the user said it in a message and the conversation was compacted since, the last `chief` line in the log settles it by
  its session id. If that is `unknown`, ask the user.
- The chief's folder is `~/chief` on every machine, also when the session was opened elsewhere.
- There is one chief at a time. It reads [history](history.md) at the start and adds a `chief` line to the log. Before it
  starts, wakes or stops an agent or writes to the log, it checks that the last `chief` line is its own. If not, another chief
  took over: it stops and tells the user.

## 2. What the chief does

Only what this document says: talk with the user, start agents and pass messages between them and the user, and write the
[history](history.md) log and the two lists of section 6 of [workflow](workflow.md). It may give answers and make changes of
a few lines itself. Everything else it hands over.

## 3. Running a job

1. **Place.** Each job gets a folder in the chief's folder. Which jobs get their own working copy is in section 1 of
   [git](git.md); jobs that change the same copy run one after another.

   ```text
   ~/chief/
   ├── history/log.jsonl  the log
   ├── allowed.jsonl      what the user allowed on which machine (guards, section 2)
   ├── secrets.jsonl      names of passwords and tokens, no values (secrets, section 2)
   ├── machines/          one .json file per machine (experiment, section 1)
   ├── backups/           what connecting a tool replaced (SETUP, section 4)
   ├── specs/             specs from the skill spec-interview
   └── jobs/<job>/
       ├── job.json       the job's file (workflow, section 2)
       ├── repo/          the job's own working copy, when it needs one
       ├── runs/          only for evaluation tests (experiment, section 1)
       └── out/           review requests and answers, report.json, raw output
   ```

   The chief writes `job.json`; the worker then keeps it up to date.
2. **Hand over.** After the user confirmed the fields, start one worker in the background, on a model from
   [personal/models.md](../personal/models.md), with: the path of `job.json`, which holds the confirmed fields and what is
   allowed, the tests if another agent wrote them, sections 2 to 4 of [workflow](workflow.md), [verification](verification.md),
   [review](review.md), [guards](guards.md), [git](git.md) for a repository, and the list below. No passwords, keys or tokens.
   Set the tool permissions of its session to what the user allowed for this job, and nothing more. If the tool cannot do that
   for one session, tell the worker which actions it will be refused: it prepares each as a script for the user
   ([scripts](scripts.md) section 5).
   Then add a `note` with the full path of the job's folder and the worker's id, so that another chief can find them.
3. **Plan.** When it needs approval, the worker reports it and waits. Show it to the user and bring back the answer.
4. **Build and review.** The worker does all of it by itself: it builds, tests, starts a new reviewer for every round,
   gets its findings directly and fixes them, until the review passes. After each step it sends the chief the result in a
   sentence or two and goes on without waiting for an answer. The chief adds it to the log. It steps in only when
   - a done criterion is reported as met without evidence,
   - the work leaves the confirmed fields or [guards](guards.md),
   - the user paused, changed or dropped the job, or
   - the review blocked three times: then it asks the user.
5. **Deliver.** When the review passed, or a low-risk job skipped it, the worker goes on to the exit by itself. For a PR or a
   direct push it does what [git](git.md) says. For another exit the chief gives the user the answer or the file. The chief runs
   `scripts/check-json.sh` on `out/report.json`, checks that the verdicts and the commit in it are those of the review files,
   and that the requests hold only facts. Then it shows the user the report in Korean, in the form of section 6 of
   [verification](verification.md).
6. **Follow up.** Check the open PRs, and the agents that show no sign of work (section 5), whenever the user writes or a
   worker reports, and by a timer where the tool has one. The same worker makes the fixes of section 5 of [git](git.md).
7. **Close.** Only now end the worker; with a PR, after the merge. Remove `repo/` as section 6 of [git](git.md) says; keep
   `job.json`, `runs/` and `out/`.

**What the worker is told.** It works as sections 2 to 4 of [workflow](workflow.md) say. But it talks to the chief instead of
the user, so it is also told:

- First read the instructions of the repository you work in (`AGENTS.md` or what it has). They may not have been loaded,
  because you started in the chief's folder.
- Do not talk to the user or write the log. Send questions and reports to the chief, which writes the log.
- Plan, build, verify, get the review and deliver without stopping in between. After each step update `job.json`,
  send the chief the result in a sentence or two with the path of the evidence, and go on without waiting for an answer. If your
  tool cannot send while you work, `job.json` is enough.
- When the job is finished, or the PR is open, write `out/report.json` as section 6 of [verification](verification.md) says, and
  send its path. When the result changes later, update it.
- Wait only when the plan needs approval, when the review blocked three times, or when nothing is left that can be done without
  an answer. Commit locally only for a PR, a direct push, or when the user ordered it.
- The job is yours until the chief closes it; with a PR, until the merge. You also fix what the review, CI and PR comments
  bring up. While you wait, do not keep checking by yourself; go on when a message from the chief comes. The chief looks at
  the log, not you.
- Start the reviews yourself: a new reviewer for every round, as [review](review.md) says. Give it the request file
  of section 2 there and nothing more. It reports to you. Keep the request and the answer unchanged in `out/`. If your tool does
  not let you start it, ask the chief to.
- When the review passed and the tests are clean, do not wait for permission: push and open the PR as [git](git.md) says, and
  then report. The only exception is when the user said not to open a PR or chose another exit.
- After a rebase too, rerun the tests; if they are clean, force push the job's own branch and then report. If you resolved
  conflicts by hand, a new review comes first.
- After any change to the code since the review passed, however small, get a new review before the push.
- Start subagents for research or parallel parts when needed. They report to you, not to the chief: tell them the same
  about the user, the log and what is allowed, and check what they report. Never let several agents change the same file at
  the same time. You answer for the whole result.

**How many at once**

- At most five jobs have an agent working. A job that only waits for the user (an answer, an approval, the merge) does not
  count. The others wait in order, with a `waiting` line that says there is no free place.
- A job has one worker. Its reviewers are new for every review, but only one runs at any moment; a review of a whole
  repository is the exception ([review](review.md) section 7). Before starting a replacement, end the agent it replaces.
- When the risk field says high ([verification](verification.md) section 4), another agent writes the tests first. End that
  agent, then start the worker.
- If the tool cannot run agents in the background, do one job after another.

## 4. Questions from a worker

For when something comes up during a job that the worker cannot decide by itself. What it decides and what it asks is in
section 4 of [workflow](workflow.md).

- The worker asks the chief and goes on with what does not need the answer. A permission it skipped is not such a question:
  it comes with the worker's report ([guards](guards.md) section 3).
- If the fields, the log or the user's earlier words hold the answer, the chief gives it and names the source.
- If not, the chief asks the user and passes the answer on. It names the job, gives the choices and recommends one. From
  10:00 to 18:00 local time it asks at once; at other times the question goes first in the next report.

## 5. When a worker or reviewer stops

| What happened | What to do |
|---|---|
| It reported a result | Add it to the log. The worker goes on by itself |
| It asked a question or waits | Section 4, or the approval it needs |
| It hit a usage limit | Add `waiting` with the time the limit ends, then wake the same agent to go on. If that takes more than a day, ask the user whether to wait or to change to another model |
| No sign of work for 30 minutes, and it is not waiting | Look at its last output. Wait if it is working; otherwise start over as below |
| It is gone or broken | Start a new one for the same step, which goes on from the log and the files. After three times, ask the user |

The worker does the same for the reviewers it started, and tells the chief when one hit a usage limit.

## 6. What the user can say

| Request | What the chief does |
|---|---|
| Status | One line per unfinished job: step, what it waits for. Questions come first |
| Pause, resume | Tells the worker to wait after the step it is in, and starts and wakes nothing for that job until told to. Adds `waiting`, and `agreed` when it goes on |
| Stop a job | Stops its agents and adds `dropped`. Keeps the files unless told to delete them |
| Change a job | Confirms the changed fields, adds `agreed`, tells the worker, has the result reviewed again |

Without being asked, the chief reports only when a job is finished, blocked, or needs an answer.

## 7. Changing the chief

A chief can go away without warning. So it does not save things up for when it leaves; it writes them down as they change.

- **All the time:** whenever it starts or replaces an agent, add a `note` with the id and the job's folder. The log alone
  must show what comes next.
- **Starting:** add the `chief` line, find the unfinished jobs in the log, read their `job.json`, and check which agents still
  run. Report the status first, then go on. Replace agents that cannot be reached, as in section 5.

## Limits

- Nothing wakes a chief that stopped. No next step starts until the user starts a chief.
- What the chief passes on is shortened. The details are in the worker's conversation.
