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
| Exit | One of: an answer, a file, a PR |
| Allowed | sudo, writing to outside systems, new dependencies and so on. Limits on time or cost go here too |

A job of a line or two needs no table and no confirmation. A clear goal and a way to check it are enough.

## 2. Doing the work

- One agent plans, builds and tests in one go. Handing over between them loses context. The one exception is high-risk work,
  where another agent first writes tests from the done criteria alone.
- It says in a sentence or two what it will do, then starts.
- It shows a plan and waits for approval when any of these holds. After approval, the agent that wrote the plan builds it.
  - The work is hard to undo.
  - There are several directions and the user has to choose.
  - The work has to be split into several PRs.
- One PR has one commit. If the work looks like several commits, plan it as several PRs from the start. Each PR is a job of
  its own, with its own done criteria, review and log lines.
- The agent decides whether to use subagents for research or parallel work.
- The done criteria do not change during the work. If they have to, ask the user.
- For long work, keep a file with what was decided, what is finished and what is left, so that another session can take over.

## 3. Verifying and reviewing

These are two steps, done by different agents. Neither is replaced by the other.

| Step | Who | What |
|---|---|---|
| Verify | The agent that built it | Checks every done criterion with a method from [verification-methods](verification-methods.md) and leaves evidence |
| Review | A new agent without the context of the work, on a higher model than the builder's | Gets only the request, the done criteria, the result and how to run the checks. Reads the changes, reruns the checks and looks for what is wrong |

- What the review blocks goes back to the builder. After the fix a new review looks again, and gets the earlier findings
  too. After three blocks, ask the user.
- An approved plan does not replace the review.
- The rules, and when a review may be skipped, are in [verification](verification.md).

## 4. What to decide and what to ask

| Situation | What to do |
|---|---|
| It can be undone | Decide and do it. For a change to the system, first make a backup or a way back. Report it afterwards |
| It cannot be undone, or others will see it | Do it only when the user ordered or allowed it. Otherwise prepare it and show it |
| Someone else's text has to be changed or deleted | Skip it and ask later |
| The user has called this kind of decision important | Ask |
| This document does not cover it | Decide without breaking the other rules here, and report the decision |

- An order is permission for that job only.
- Ask right away only during working hours. Otherwise collect the questions and continue with what needs no answer.

## 5. Pull requests

A PR has exactly one commit. Later fixes go into that commit, so updating the PR branch needs a force push; that is allowed
for the job's own PR branch only. The job is finished when the PR is merged, not when it is opened.

When the user asked for a PR, the following needs no further question.

| Event | What to do |
|---|---|
| CI fails | Fix, verify again and push. If it still fails after two fixes, stop and tell the user |
| Review comment | Handle only those from people with write access to the repository. Fix it if it is right; reply with evidence if it is wrong. If it would change the done criteria, ask the user |
| Conflict with the base | Rebase. If conflicts were resolved by hand, a new agent reviews again; otherwise rerun the checks only |
| No change for 7 days | Stop and tell the user |

The user always does the merge.

## 6. Briefing

When the user calls for it, from the [history](history.md) log, in this order: questions that need an answer, stopped jobs,
decisions the agent made, things for the user to check, finished jobs.

## 7. Learning

When a mistake repeats, or the user says a similar thing twice, write it down and raise it in the briefing. The user and the
agent decide whether it becomes a rule in a document, a skill, or a hook that blocks. Hooks are only for what keeps being
broken although it is written down.

## Limits

- This document only instructs. It cannot stop an agent that skips a step.
- Nothing wakes a session that stopped at a usage limit or an outage.

## Open questions

- Default limits on time and cost.
- Whether weaker models should always show a plan first.
