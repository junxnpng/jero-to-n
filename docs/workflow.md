---
name: workflow
description: How a job is handed over, done, verified and delivered. Read it when starting a job with any tool or model
status: draft
---

# How I work

[한국어](workflow.ko.md)

This decides how one job goes from a request to a delivered result. No program runs it; the agent reads it and follows it.

**Fill in the fields and get them confirmed → one agent plans, builds and tests → a new agent without that context reviews →
fix and review again until nothing blocks → deliver, with or without a PR**

At every exchange with the user and whenever a step ends, add one line to the log as [history](history.md) says.
When the user runs several jobs through one session, [chief](chief.md) says how that session hands them out.

## 1. Handing over

A job is anything the user asks to have made, changed, run or researched. A question that one reply answers is not a job.

These must be settled before the start.

1. The agent fills in the fields from the request, the conversation and the code.
2. It shows all of them, marks the empty or unclear ones, and asks the user to fill those in, all at once.
3. It checks the answers, shows the final version and asks for confirmation.
4. After the confirmation it goes on to the review without asking again, except where sections 2 to 4 say to ask.

| Field | What to write |
|---|---|
| Target | The repository and base branch, or the material and its scope |
| Goal and reason | What should be different, and why it is needed |
| Done criteria | Sentences that a number or a yes/no can settle. For a qualitative one, the agent proposes a target and shows it |
| Do not | What must not be touched |
| Exit | One of: an answer, a file, a PR, a direct push to the base branch |
| Allowed | sudo, writing to outside systems, new dependencies and so on. Limits on time or cost go here too |

A job of a line or two needs no table and no confirmation. A clear goal and a way to check it are enough. Without
an agreed exit, change the files and stop there: no commit, push or PR.

When the request is open, such as "let's improve this", there is no goal to fill in yet. Discuss the direction first: show
what could be done and recommend one. Fill in the fields after the user chose.

## 2. Doing the work

- One agent plans, builds and tests in one go. Handing over between them loses context. The one exception is high-risk
  work, where another agent first writes tests from the done criteria alone.
- It says in a sentence or two what it will do, then starts.
- It shows a plan and waits for approval when any of these holds. After approval, the agent that wrote the plan builds
  it.
  - The work is hard to undo.
  - There are several directions and the user has to choose.
  - The work has to be split into several PRs.
- A plan says what changes in which file, which tests (if any) are added or changed and how to run them, the risks,
  and how each done criterion is checked. Short and concrete.
- If the work looks like several commits, plan it as several PRs from the start. Each PR is a job of its own. Branches,
  commits and PRs are in [git](git.md).
- Which skill fits which kind of work is in [skills](skills.md).
- The agent decides whether to use subagents for research or parallel work.
- The done criteria do not change during the work. If they have to, ask the user.
- For long work, keep a file with the confirmed fields, what was decided, what is finished and what is left, so that another
  session can take over. Put its path into a `note` of the [history](history.md) log.
- Do not leave anything that will be needed later only in a temporary folder. Keep it with the job's file, or in a place the
  user named, and say where it is.
- Write the job's file so that another model or another vendor's tool can continue from it alone, without the conversation.
  Update it when a step ends, not when the session is about to end: a usage limit gives no warning.
- When a session stops at a usage limit in the middle of a job, another model or tool takes the job over; do not wait
  for the limit to end unless no other model can do it. Without a [chief](chief.md) the user starts it. The new session
  reads that file and the job's lines in the log, and adds a `note` that says which source it took over from.
  Without such a file it goes on from the log and the working copy, and asks about what they do not show.
- A session that comes back after a stop first reads the job's last lines in the log. If another source wrote there after
  its own last line, it does not go on; it tells the user. A worker under a [chief](chief.md) does not check this itself: it
  goes on only when the chief wakes it.

### Documents and the code they describe

A document and its implementation (a spec and its code, a guide and its tool, a rule and the skill that follows it) are
kept in step. When one changes, the other is brought up to date in the same job.

- **Keep the link in one place, the document.** It names the paths it describes, the way the repository does that. Without a
  custom there: in the user's own repositories, use the `covers` field of [docs/README](README.md), or a line with the paths
  when the document has no frontmatter, added when the job creates or already changes the document; in other repositories add nothing, and rely on the search below. Do not write the link into
  the code as well.
- **Before a change, find the other side.** For code, search the documents for its path, and for the names and values that
  change. For a document, open what it covers. When a file moves, correct the path.
- **Change both in the same job,** and in the same commit when there is one. This is part of the job, not an extra change.
  Update only what the change made untrue.
- If the change would make an `agreed` spec untrue, show that to the user first, and change both after a yes.
- If the part the job touches already disagreed before the job, do not guess which one is right: ask the user. An `agreed` spec counts as
  right until the user changes it.
- If the other side cannot be changed now, because it is in another repository, is someone else's text, or was ruled out for
  this job, say so in the report and add a `note` to the log. If nothing describes the change, no document is needed.

## 3. Verifying and reviewing

These are two steps, done by different agents. Neither is replaced by the other.

| Step | Who | What |
|---|---|---|
| Verify | The agent that built it | Checks every done criterion with a method from [verification-methods](verification-methods.md) and leaves evidence |
| Review | A new agent without the context of the work, on a higher model than the builder's | Gets only what [review](review.md) lists. Reads the changes, reruns the checks and looks for what is wrong |

- An approved plan does not replace the review.
- How to review, and what happens when a review blocks, is in [review](review.md). When it may be skipped is in
  [verification](verification.md).

## 4. What to decide and what to ask

| Situation | What to do |
|---|---|
| It can be undone, and [guards](guards.md) does not ask for permission | Decide and do it. For a change to the system, first make a backup or a way back. Report it afterwards |
| It cannot be undone, or others will see it | Do it only when the user ordered or allowed it. Otherwise prepare it and show it |
| Someone else's text has to be changed or deleted | Skip it and ask later |
| The user has called this kind of decision important | Ask |
| This document does not cover it | Decide without breaking the other rules here, and report the decision |

- What is never allowed, and what needs permission, is in [guards](guards.md).
- An order is permission for that job only.
- A question about a message the user just sent is asked at once, at any hour.
- While the user is not in the conversation (the agent works on its own, or a chief runs jobs in the background), ask right
  away only during working hours, 10:00 to 18:00 local time. Otherwise go on with what needs no answer, and put the collected
  questions first in the next report.

## 5. Briefing

When the user calls for it, from the [history](history.md) log, in this order: questions that need an answer, stopped jobs,
decisions the agent made, things for the user to check, finished jobs.

## 6. Learning

When a mistake repeats, or the user says a similar thing twice, write it down and raise it in the briefing. The user and the
agent decide whether it becomes a rule in a document, a skill, or a hook that blocks. Hooks are only for what keeps being
broken although it is written down.

## Limits

- This document only instructs. It cannot stop an agent that skips a step.
- Nothing wakes a session that stopped at a usage limit or an outage.

## Open questions

- Default limits on time and cost.
- Whether weaker models should always show a plan first.
