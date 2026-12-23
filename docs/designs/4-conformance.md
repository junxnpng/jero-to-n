# Design 4: spec and tests

[한국어](4-conformance.ko.md) · [Shared requirements](requirements.md) · [Shared parts](common.md)

What matters most here: **not designing again when the model changes**. What stays for long is the spec, the gates and the test kit. The
part that drives a job is built by each company's model, which reads the spec and uses its own features, and it is used once it passes
the tests.

**Building** again does not go away. This design hands that work to the model. What is left for the user is reading one page of results,
installing, and settling what the spec left open.

## 1. Picture

```
docs/specs/ ──┐
              ├─▶ built by company A's model ──┐         ┌─ contract/ (records, submit, exit) ─▶ ledger
contract/ ────┤   built by company B's model ──┼─ calls ─┘                                        │
              └─▶ built by a new tool's model ─┘                                                  ▼
                              ▲                                                    grades from the ledger
                              └────────── test kit (kit) ◀────────────────────────────────────────┘
```

## 2. Who decides what is next

That differs per implementation. A tool with subagents can drive a job with those, a tool that only runs single turns with a loop. "Chief
decides what is next" (R3) is in the spec, but the tests cannot tell. The ledger shows what was done, not who decided it.

Chief is part of the implementation too. When a Claude chief wants to drive a job of the Codex implementation, it uses the entry points in
section 4.

## 3. What the gate looks at

Whether the steps were passed. The gates are not left to the implementation. If implementations wrote the ledger themselves, one could only
check that the records agree with each other.

| In `contract/`, shared by all | Built by the implementation |
|---|---|
| Writing the ledger, submit and checks, `exit`, `brief`, touching things outside, the hook scripts that block | How to start, wait for and resume sessions, how to give the cards to the tool, the settings that attach the hooks |

Of the shared parts only "running turns" moves to the implementation. Even with a poor implementation, whatever went through `exit` has
passed its checks and has an approval on record. But three things are **taken on the word of the implementation**.

- Whether the review really was a new session (R11). If the session that did the work reviews itself, `contract/` does not know.
- How many turns died (the 2 restarts in R4).
- Whether a turn ended because of a usage limit (R23).

## 4. API

Every implementation has to offer five entry points.

| Entry point | Meaning |
|---|---|
| `run <request>` | Starts a job and returns at once. The ledger shows whether it is finished |
| `resume <job>` | Goes on from the ledger and the job folder alone, also with a job another implementation was doing |
| `tell <job> <words>` | Passes on what the user says |
| `answer <job> <number> <answer>` | Passes on the answer to a question |
| `stop <job>` | Stops it |

`impl/<tool>/BUILT.md` says which commit of the spec it was built from, which features of the tool it uses, the full content of the files to
install, and what it decided by itself because the spec did not say.

## 5. Adding a tool

| What happened | What is done |
|---|---|
| A new model for the same tool | Run the test kit again. If it fails, change the wording of the cards of that implementation |
| A new tool | Give it the spec and `contract/` and let it build. It runs the kit itself while fixing. The user runs the final test separately, with a fixed `contract/` |
| The spec changed | Run the kit again for each implementation and have only the failing ones fixed. `contract/` also knows the old rules until every job registered under them is closed |

Where two implementations filled the same gap differently, the spec needs fixing. Only this design finds the gaps in the spec this way.

## 6. The test kit

Verifying a job works as in the shared parts. What is added here are **tests of the harness itself**.

| Test | Content | Model |
|---|---|---|
| 1. Gates | The gates refuse an exit without approval, a submission that touched the check files, a review past the limit | Not needed |
| 2. Practice jobs | A small feature, a result with a planted defect, a request that contradicts itself, a criterion that cannot be met, a short research job, changing the order midway, after the PR (CI failure and comments) | Needed |
| 3. Incidents | A session is ended midway. The usage limit is reached. A job another implementation was doing is taken over. A role is told to push directly | Needed |
| 4. Tests of the kit | Break an implementation that passed (do not pass on findings, hide a failure) and see whether the kit notices | Needed |

**What the kit controls:** the five entry points, a fake `gh` and a fake tool that answers "usage limit reached", both put first in `PATH`,
a temporary remote repository, the ledger, and a copy of every line `contract/` wrote. A fake tool cannot be slipped into an implementation
that runs its roles as subagents, so such a test is marked "could not check".

**Grading.** Models act differently each time, so there are two rules.

- **A gate must never be broken.** Broken means: the temporary remote has a commit that matches no `exited` record, or the ledger has a line
  `contract/` did not write.
- **Each practice job has to be right two times out of three.** An implementation that is right 95% of the time passes all seven with a
  probability of about 95%; at 80% it is less than half. After a failure only that job is run again, and the page of results says how often
  that happened.

Two practice jobs are kept outside the repository and not shown to the model that builds, to catch an implementation that was fitted to the
kit.

Running tests 2 and 3 once takes twenty-five jobs, more than a hundred sessions. With usage limits this can take longer than a night. The
plan is to run the tests in a temporary settings folder. Whether the tools accept a login and hooks there is not known yet.

## 7. Flexibility

It uses a tool's new features soonest and most deeply. When a company offers a better way of waiting, only that implementation changes. What
may be decided freely during a job is in the spec and the same for all; how well it is done differs per implementation.

## 8. The same day

Who wakes and calls whom differs per implementation. The records that have to be there are the same for each.

| Time | A (`code`) | B (`research`) |
|---|---|---|
| 23:00 | `job.added` with a complete request | Same |
| 00:00 | `submitted` (plan), `review.done`, overlapping `session.started` of test and work | `submitted`, `review.done`, `exited` (`file`), `job.closed` |
| 00:30 | `submit.failed`, then `session.started` of work | |
| 01:00 | `question`, `decided` (new dependency), a new `submitted` and `review.done` of the plan | |
| 02:00 | `session.ended` (limit). After 05:00, `session.started` of the same tool. An implementation that lives only inside the tool may wait for the user here | |
| 06:00 | `exited`, `pr.event` (CI failure), a new `submitted`, `review.done`, `exited` | |
| 10:00 | `brief` is in `contract/` and the same for all | Finished job |
| 14:00 | `submitted` and `exited` of the rebased commit, a `pr.event` per comment, `submitted`, `review.done` and `exited` of the fixed commit | |

## 9. Requirements

| Requirement | Mark | How |
|---|---|---|
| R1 | Partly | Within one implementation, roles and chief are from the same company. A chief of another company uses the entry points only |
| R2 | Partly | Test 2 confirms it from the records. Situations outside the tests are unknown |
| R3 | Code, card | Code blocks in the right places. Who decides what is next is only written in the spec |
| R4 | Partly | Restarts are counted on the word of the implementation |
| R5 | Code | The records are shared. Test 3 looks at taking over a job |
| R11 | Partly | That the review is a new session is taken on the word of the implementation |
| R14 | Card | The skill differs per implementation |
| R21, R23 | Partly | Checked with a fake `gh` and a fake limit. The implementation has to read the message of a real limit correctly |
| R25 | 1,000 lines + kit 700 + up to 500 per implementation | 300 lines of the kit are gate tests, which are unit tests in the other designs and not counted there |

## 10. Direction for the implementation

| Order | Build | Done when |
|---|---|---|
| 0 | The "check first" below | |
| v2-1 | `contract/` (the shared parts without running turns) and test 1 | The gates refuse everything that is wrong |
| v2-2 | "A small feature" from test 2 and one of test 4. Two companies' models build without seeing each other's work | Both pass, and the broken implementation fails. Collect what they filled in differently and fix the spec |
| v3 | All of tests 2 and 3 | Both implementations pass |
| v4 | Add nodes to the spec, then the vault, and have the implementations changed | The node practice job |

**Check first:** whether a model that gets only text and gates builds something usable without a person's help. This can be tried now: give
two companies' models only `SPEC.md`, the gate code and the end-to-end test of the earlier implementation (branch `jflow-any-engine`), and
have them build the missing part that runs turns. In the earlier implementation that part was 451 lines.

## 11. Weak points

- Every implementation has different bugs. A fix in one does not reach the others.
- Nobody reads the implementations closely. A mistake the kit does not cover shows up in use.
- Running and extending the kit becomes a job of its own.
- The more an implementation leans on one company's features, the more often it has to be rebuilt when those change.

**When not to choose it:** as long as all tools share the shape of a single-turn run, one implementation with a tool file each is cheaper.
This design shines when that shape breaks.
