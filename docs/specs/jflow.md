---
name: jflow
description: The roles, steps, records, gates and session API that take a job to a reviewed result. Read before changing how jobs run or adding an agent tool.
status: draft
---

# jflow

[한국어](jflow.ko.md)

jflow takes a job from a request to a reviewed result with separate agent sessions. This page is the
part of it that does not change when the model, the agent tool or its API
changes. It names no company and no tool. Anything that is not needed to keep these five
sections true is an extension and is described elsewhere.

## 1. Roles

| Role | Does | Never |
|---|---|---|
| chief | Reads the ledger, decides the next step, runs the sessions, talks to the user | Makes or edits the result |
| plan | Writes the plan: the goal, the boundary and numbered acceptance criteria | Edits the result |
| test | Writes the tests from the plan (code jobs only) | Writes the implementation |
| work | Makes the result and sends it out | Edits the submitted tests |
| review | Judges one plan or one result, in a new session each round | Edits what it reviews |

A session never reviews what it made.

## 2. Steps

```
plan → plan review → work (code jobs: test and work) → work review → exit
```

- A review answers `approve` or `changes`. On `changes`, the session that made it fixes it and
  submits again, and a new review session looks at it.
- Every loop has a limit. Past the limit the job stops and waits for the user.

## 3. Records

The ledger is one file of lines that are only added, never edited. It is the only shared state:
a new chief can go on with a job from the ledger and the files it names.

| Record | Written by | Says |
|---|---|---|
| `job.added` | chief | What to make, the kind of job, where the result goes |
| `step.started` | chief | Which step, which round |
| `submitted` | plan, test, work | The exact result (a commit or a file hash), and whether its check passed or was skipped |
| `review.done` | review | The verdict, and the exact result it judged |
| `question` | any session | What must be decided |
| `answer` | chief | The decision, and who made it |
| `exited` | work | Which result went where |
| `job.stopped` | chief | Which limit was reached |
| `job.closed` | chief | Why the job ended |

## 4. Gates

Code checks the gates; no session can decide to pass one.

| Gate | Lets through |
|---|---|
| Submit | A result whose tests are the submitted ones and whose check passed. A job without a check is recorded as skipped |
| Exit | Only the exact result that has a submit record and an approved work review, under an approved plan |

Code checks gates and record formats. Deciding the next step is the chief's work and is not put
in code.

## 5. Session API

The chief uses these four calls and no command of an agent tool.

| Call | Gives | Returns |
|---|---|---|
| `start` | Role, job folder, first message | A session name |
| `wait` | Session name, time limit | Ended or still running |
| `resume` | Session name, next message | The same session, or a new one that goes on from the ledger |
| `stop` | Session name | Stopped |

A session gets its role as a card to read, and answers by writing files and records. Supporting a
new tool means implementing these four calls for it, and nothing above this section changes.

## Limits

The records and gates hold with any model, because code checks them. How well the chief follows
its card, and how good the result is, depend on the model. Before a new model is used, the same
practice job is run with it.

## Open questions

| Question | In this draft | The other choice |
|---|---|---|
| Does a separate session write the tests? | Yes, for code jobs, so that work does not pass its own tests | No test role. Lighter, but work writes and passes its own tests |
| What happens when work reaches a limit? | The job stops and waits for the user | The job goes back to the plan once, then stops. It can recover unattended, but needs more records and rules |
