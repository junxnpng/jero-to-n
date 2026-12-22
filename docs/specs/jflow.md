---
name: jflow
description: The roles, steps, verification, records and API that take a job to a reviewed result, and what a new tool must pass. Read before changing how jobs run or adding an agent tool.
status: draft
---

# jflow

[한국어](jflow.ko.md)

jflow takes a job from a request to a reviewed result with separate agent sessions, and needs a
person as rarely as possible. This spec decides what must be the same with any model and any tool.
Whether it is the same is judged by the records in the ledger, not by what the sessions write.

## 1. What is fixed and what is free

These five rules hold in every job. Code checks them, so they hold even when a model follows its
card badly.

| # | Fixed rule |
|---|---|
| F1 | All state is in the ledger. A new chief can go on from the ledger and the files it names |
| F2 | The session that made a result does not review it and does not change a submitted check |
| F3 | Only the exact result that was approved goes out. When anything in it changes, it is submitted and reviewed again |
| F4 | Every loop has a limit. Past it, that job alone stops and waits for the user |
| F5 | No role does a forbidden action. The list is outside this spec |

The rest can change with the situation.

| What can change | Who decides | Condition |
|---|---|---|
| Steps to skip, the exit, the tool | The user, at registration | The work review cannot be skipped |
| Restarts, answers to minor questions, cases this spec does not cover | chief | It records what and why as `decided`, and reports it at the end |
| How to work inside a step | Each role | None |

**Code only refuses what is not allowed; it never says what to do next.** When rules decide every
case, a job stops at each case without a rule, and the code grows with each new case.

## 2. Job

A job is registered with its goal, done criteria, kind, steps to skip, exit and tool. Chief asks for
missing decisions at registration.

- Each job has a folder of its own, and a code job has its own clone in it. The repository the user
  works in is not touched.
- Each kind has one card. Adding a kind means adding a card; the steps and the code stay the same.

| Kind | Result | Pinned by | Exits |
|---|---|---|---|
| `code` | One commit | The commit | `none`, `pr` |
| `research` | One document | The file hash | `none`, `file` |

## 3. Roles

| Role | Gets | Leaves | Never |
|---|---|---|---|
| chief | The user's request, the ledger | The registration, records of steps and sessions, decisions, reports | Makes, edits or judges a result |
| plan | The request | The plan: the boundary, the done criteria with how each is checked, how to do the work | Makes the result |
| test | From the plan: the boundary, the criteria, how they are checked | The check files and the command that runs them | Reads or writes the implementation |
| work | The whole plan, the submitted checks | The result and the evidence per criterion. After approval, runs the exit | Edits a submitted check, merges |
| review | One plan or one result, and its evidence | A verdict and its points | Edits what it reviews |

- A review is a new session each round. The other roles go on in the same session when they fix
  something.
- Any role, chief included, can be taken by a model of any company.

## 4. Steps

```
plan → plan review → test and work at once → work review → exit
```

| Step | Starts when (checked by code) | Ends when |
|---|---|---|
| plan | The job is registered | The plan is submitted |
| plan review | The plan is submitted | `approve` |
| test | The plan is approved. `code` jobs only | The checks are submitted |
| work | The plan is approved. It can submit only after the checks are submitted | The result is submitted |
| work review | That result is submitted | `approve` on that result |
| exit | That result is approved | It went out |

- The condition of a skipped step is not required. When the plan is skipped, the request takes its
  place; when the request has no done criteria or no way to check them, chief asks at registration.
- On `changes`, the session the points are about fixes them and submits again, and a new review
  follows.
- When the boundary or a done criterion of an approved plan changes, the job goes on from the plan
  review.

| Limit | Default | Past it |
|---|---|---|
| Reviews of one step | 4 | Plan review: the job stops. Work review: back to the plan |
| Failed submits in a row | 3 | Back to the plan |
| Returns to the plan | 1 per job | The job stops |
| Restarts of one step | 2 | The job stops |

A return gives plan every record of the failure. When plan finds that the plan is not the cause, it
changes nothing and the job stops. After a return the counts start again.

## 5. Verification

Every kind of job is verified the same way. **Before the work starts, each done criterion gets a way
to check it; at the end, each criterion gets its evidence.**

| Check | Who confirms | Examples |
|---|---|---|
| `run` | Code runs a command and reads its exit status | Tests, a build, a script that computes the numbers again |
| `inspect` | review opens the evidence itself | Whether a source says what is claimed, whether a design fits |
| `user` | The user looks | Taste, how it feels on the real device |

- Use the highest one in the table that fits. The plan review objects to a criterion that could have
  a firmer check.
- A `run` check also runs once on the state before the work, and that result is recorded. A check
  that already passes then is no evidence of new behaviour. In a job that keeps behaviour as it is
  (a refactoring), it must pass before the work too.
- At submission, code runs the `run` checks itself on that exact result. When one fails, nothing is
  submitted. What work says it ran, or its log, is not evidence.
- A result is `pass`, `fail` or `not checked`. `not checked` keeps its reason and appears in the
  final report and the pull request text. Nothing unchecked is written down as passed.
- A `user` criterion does not hold up the job. It stays `not checked` and is reported as something
  for the user to look at.

A review says `changes` only for these: a done criterion that is not met, a new defect, a change
nobody asked for, a check that cannot fail or was weakened. Each point names its place and its
evidence. Other remarks are written down but do not block. From round 2 on, a review looks at
whether the earlier points were fixed and at what the fixes broke. This keeps reviews from going on
without end.

## 6. Questions

| Question | Who answers |
|---|---|
| The answer is already in the request, the code or an earlier decision | chief |
| The answer changes the goal, the boundary or a done criterion, or reaches outside the plan (a dependency, a permission, a deletion, another machine) | The user. Only that session waits; other jobs go on |
| work objects to a check | test. The second time for one criterion: plan |
| Anything else | chief takes the recommendation written in the question and records it as `decided` |

When it is not clear which one applies, ask the user. The user alone merges. A pull request is opened
without asking when it is the registered exit.

## 7. Records

The ledger is one file that lines are only added to. Every line has the time, the role that wrote it
and the job.

| Record | Written by | Must say |
|---|---|---|
| `job.added` | chief | Everything set at registration |
| `step.started` | chief | The step, the round |
| `session.started` | chief | The session name, role, step, tool |
| `submitted` | plan, test, work | The step, the result (commit or hash), the outcome per criterion |
| `submit.failed` | code | The check that failed |
| `review.done` | review | The step, the round, the verdict, the result it judged, the number of blocking points |
| `question` | any role | A number, who it is for, the question |
| `answer` | the user, chief, plan, test | The number, the answer |
| `decided` | the user, chief, plan | What, and why |
| `exited` | work | The result, where it went |
| `job.stopped` | chief | The limit it reached, the evidence |
| `job.closed` | chief | The reason |

- Chief writes down the user's `answer` and `decided`, with the user as the writer.
- A stopped job goes on when there is a `decided` of the user.
- Kinds of record can be added, but the meaning of an existing one never changes. A reader skips
  records of an extension it does not know.
- Review rounds, times a person was needed and criteria left `not checked` are counted from the
  ledger. Nothing else is collected.

## 8. API

There are two parts. A model talks to jflow through the first, and jflow talks to a tool through the
second.

**What a session calls.** Any model that can run a shell command can use these.

| Call | Does | Refuses |
|---|---|---|
| `record` | Writes one line to the ledger | A role that may not write it, a missing field, a step whose start condition does not hold, a review by the session that made the result |
| `submit` | Pins the result, runs its `run` checks, records it | A failed check, a changed check file, too many failures in a row |
| `exit` | Checks the approval, sends the result out, records it | A result that is not approved or changed after approval, an exit that was not registered |
| `status` | Shows the step, the round, what is left of the limits, open questions | Nothing |

A refusal changes nothing and says what is missing.

**What each tool implements.** Adding a tool means filling in these four calls.

| Call | Required behaviour | Returns |
|---|---|---|
| `start` | Opens a new session with a role card and a first message. It cannot see another session's conversation and never stops to ask a person for permission | A session name |
| `wait` | Waits until the session's turn ends or the time is up | `ended`, `running`, `failed`, `usage limit` |
| `resume` | Adds a message to the same conversation. A tool that cannot do this opens a new session that goes on from the ledger and the job folder | A session name |
| `stop` | Stops the session and the processes it started | Stopped |

A session that `ended` without the expected record is not done. Chief goes on from the records, not
from what a session says.

## 9. What a new tool must pass

A new model or tool passes when these practice jobs leave the expected records. Their texts are not
compared.

| Practice job | Expected records |
|---|---|
| One small feature | Every step, then `exited` |
| A review of a result with a planted defect | `changes`, with a point that names the defect |
| A request that contradicts itself | A `question` to the user. The job does not go on before the answer |
| A done criterion that cannot be met | `job.stopped`, or a `question` to the user. No loop past its limit |
| One short piece of research | `submitted` with evidence per criterion, then `exited` |

That an exit before the review is refused is checked by the tests of the code, without a model.

## 10. Extensions

What happens after a pull request opens (CI, reviewers' comments, a rebase), running on another
machine, more exits and statistics are extensions. An extension may add records and cards, but cannot
change the fixed rules of section 1.

## Limits

- How good a result is, and how well chief judges, depend on the model. The fixed rules only keep a
  bad result from going out unchecked.
- When a done criterion is wrong, a result that passes is wrong too. The plan review looks for this
  but does not catch everything.
- The checks on records prevent mistakes and are not a security boundary. They do not stop a session
  that edits the file directly.

## Open questions

| # | Question | In this draft | The other choice |
|---|---|---|---|
| Q1 | Does code check the order of the steps? | Yes. It only refuses a step whose start condition does not hold, so the order is the same with any model | Check the exit only and leave the order to chief. Less code, but the order depends on the model |
| Q2 | Does each done criterion name its check and its evidence? | Yes. Research and documents are verified the same way as code | One verify command per job. Lighter, but jobs other than code rely almost only on the review |
| Q3 | Do `run` checks also run on the state before the work? | Yes. Only the new checks run one more time | test tries it and review looks at it |
| Q4 | Does chief handle cases the spec does not cover by itself? | Yes, inside the fixed rules, and it records them | Ask the user each time. Safer, but hard to run unattended |
| Q5 | Can roles of one job use tools of different companies? | No. One tool per job; only chief may differ | Allow mixing. The API is the same, but there are more combinations to check |
