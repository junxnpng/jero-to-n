# Design 2: runner

[한국어](2-runner.ko.md) · [Shared requirements](requirements.md) · [Shared parts](common.md)

What matters most here: **running the same way with any model**. A small program (the runner) knows the usual path and drives the job.
Models are called one turn at a time. Chief is called only for situations that are not in the table.

## 1. Picture

```
user ⇄ front desk ── add / answer / tell / brief ──▶ ledger
                                                 ▲ │ next(ledger): looks up the next thing in the table
                                                 │ ▼
                        jflow run <job> ── one turn ──▶ plan | test | work | review
                             └── not in the table ──▶ one chief turn ──▶ one of the fixed answers
```

## 2. Who decides what is next

The runner. It reads the ledger, does the first row of the table that matches, and looks again at once. This is the whole table.

| # | The ledger now | Next |
|---|---|---|
| 1 | A turn died, or ended because of a usage limit or a tool outage, and has not been resumed since | Resume it: a dead one at once, the others after waiting for the end of the limit or outage |
| 2 | There is an order by the user (`tell`) or an answer by chief that has not been done | Do it |
| 3 | There is a `plan.returned` and plan has not been called since | Resume plan with the reason |
| 4 | There is a question chief has not seen | One chief turn |
| 5 | A question has its answer and the role that asked has not been called yet | Resume that role with the answer |
| 6 | There is no plan, it was not skipped, and plan has not been called yet | plan |
| 7 | The submitted plan has no review | Plan review |
| 8 | The last plan review is `changes` and plan has not been called since | Resume plan with the findings |
| 9 | It is a plan-only job and the plan is approved | Close it |
| 10 | Test or work has not been given the plan that is approved now | Call them together with that plan. Only work when the test was skipped or no criterion is `run`. A test that has already submitted checks only when something about the checks changed |
| 11 | The last submission failed or has to be done again, and that role has not been called since | Resume that role with the reason |
| 12 | The last submitted commit has no review | Work review |
| 13 | The last work review is `changes` and the side it points at has not been called since | Resume that side (work or test) with the findings |
| 14 | The approved commit has not gone out yet | `exit`. For `none` and `file` this closes the job |
| 15 | There is a PR event that was not handled | The table in section 8 of the shared parts |
| 16 | There is a running turn, a submission on hold, a question waiting for the user, or an open PR | Wait for the next event |
| 17 | Anything else | One chief turn |

- A row that calls a role matches only when no turn of that role is running.
- Rows 10 to 14 match only while there is an approved plan, and count only submissions and reviews under that plan. While the plan is being
  changed there is no approved plan (shared parts, section 6).
- The table does not count the round limits. As in section 7 of the shared parts, code writes `plan.returned` or `job.stopped`. The
  runner of a stopped or closed job ends.

Chief has six answers: `try again`, `pass this on and resume` (with the role), `change the plan and review it again`, `allow` (with the
kind), `ask the user`, `stop`. It can give two together. If chief would be called again after its answer was carried out, without any new
submission, review or answer in between, the job is recorded as stopped.

Neither an order nor an answer by chief can **get around a gate**. The code that handles submit and exit is separate from the table and
looks at the approval itself, whoever gave the order.

### Isn't this the old flow program again?

In the first jflow a program drove the path too, and it grew to 8,000 lines because it stopped at every case without a rule. About half
of that risk is here as well. Two things are different.

- Where there is no rule it does not stop but gives chief one turn.
- The table, chief's answers and the format of `out.json` grow only after chief was called three times for the same reason. The runner
  records the reason each time it calls chief, so this can be counted.

The second is a promise, not a mechanism. If it is not kept, this becomes the first jflow again. Even the table in this document went
from 15 rows to 17 over two reviews, and a third added conditions.

## 3. What the gate looks at

Whether the steps were passed. The shared parts as they are.

## 4. API

For the user: `add`, `answer`, `tell <job> <what to do>` (for example "one more work review", "tell work this"), `brief`, `run`, `stop`.

For models: only the `out.json` of the shared parts. Chief leaves its answer in `out.json` too.

## 5. Adding a tool

One tool file is enough. There is no condition on the chief seat either. Any tool that can run a single turn can take every seat.

The runner has to be started outside a sandbox. Started by a front desk inside one, it would live with the network blocked. With such a
tool the front desk shows the command, and the user starts it once in a terminal. The runner holds a lock file per job, so there are
never two.

## 6. Flexibility

Only when chief is called and when the user uses `tell`. Chief cannot step in by itself because "this job looks odd". Changing the path
means changing the table, which is code.

## 7. The same day

| Time | A (`code`) | B (`research`) |
|---|---|---|
| 23:00 | The front desk fills in the request and shows the criteria turned into numbers. `add` and `run`. The front desk can be closed | Same |
| 00:00 | Through rows 6 and 7 to row 10: test and work start together | Rows 6 → 7 → 10 (work only) → 12 → 14, out through `file`, and closed |
| 00:30 | Row 11 | |
| 01:00 | Row 4, one chief turn: `allow` and `change the plan and review it again`. Row 5 gives work the answer and it goes on; when the new plan is approved, row 10 gives it that plan | |
| 02:00 | Row 1. It waits until 05:00 and goes on. No tokens are used | Finished |
| 06:00 | Row 14 opens the PR; row 15 picks up the CI failure and calls work | |
| 10:00 | `brief` from any tool. A runner that is down shows up under "stopped" | Finished job |
| 14:00 | Row 15: the rebased commit goes out first, then the comments go to work | |

## 8. Requirements

| Requirement | Mark | How |
|---|---|---|
| R1 | Code | A single-turn run is enough for every seat |
| R2 | Code | The path is in the table |
| R3 | **Different** | It blocks in the same places. But normally the runner decides what is next |
| R4, R5 | Code | A runner that died works everything out again from the ledger |
| R14 | Partly | Only when chief is called |
| R21 | Code | Watches for 7 days without tokens. With the computer off, it stops until the next `brief` |
| R23 | Partly | Waits without tokens and goes on. The computer has to be on, and it was not checked yet with a real limit of the two tools |
| R25 | 1,670 lines | Chief's card is about 120 lines |

## 9. Direction for the implementation

Add the `next` table (120 lines), the loop (50 lines) and the handling of chief's answers (100 lines) to the shared parts.

| Order | Build | Done when |
|---|---|---|
| v2-1 | The shared parts, `next`, a fake tool | For every combination of kind, skipped steps and exit there is a test that runs to the end without a model. Row 17 is not reached in any of them |
| v2-2 | Cards and two tool files | A small code job and the review of a result with a planted defect both end as expected with both tools |
| v3 | After the PR, `research`, the other practice jobs | As in design 1 |
| v4 | Nodes, then the vault | As in design 1 |

**Check first:** whether the table handles every state correctly. `next` is a pure function of the ledger, so this can be seen without a
model. The table in this document went through 2,808 runs of a simple simulation that mixed kind, skipped steps, exit, order of finishing,
failures and plan changes midway. No state came up without a matching row, and no commit of an old plan went out. After that: what the two
tools leave behind at a usage limit, and whether it goes on after a laptop was closed and opened again.

## 10. Weak points

- It differs from the interview decision "chief decides what is next", and it is the flow program the user was worried about.
- Every change in the way of working is a change in code.
- One wrong row calls the wrong role. The gates keep anything wrong from going out, but the job spins.
- "Runs the same way" means the same path. The quality of what happens inside a turn still depends on the model.

**When not to choose it:** it is too early while the way of working itself still changes often.
