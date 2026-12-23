# Design 5: waker

[한국어](5-waker.ko.md) · [Shared requirements](requirements.md) · [Shared parts](common.md)

What matters most here: **chief decides, and the job still gets through the night**. The program does not know the path. It waits, wakes
chief for one turn when there is an event, and carries out the orders chief leaves.

## 1. Picture

```
           ┌──────────── jflow watch (one process) ─────────────┐
    event ─▶ turn ended, limit ended, PR changed, user answered  │
           │      │ processes submissions, keeps the gates      │
           │      ▼                                            │
           │  one chief turn: card + status + memo + new events │
           │      │ orders: start, tell, act, exit, ask, stop   │
           └──────▼────────────────────────────────────────────┘
              plan | test | work | review
```

## 2. Who decides what is next

Always chief. But chief is not a long-lived session: for every event a new one starts, reads the state, leaves orders and ends. It is halfway
between designs 1 and 2.

| | Design 1 | Design 5 | Design 2 |
|---|---|---|---|
| What waits | The chief session | A program | A program |
| What decides the next step | Chief | Chief | The program's table |

Chief starts each time by reading `status` and a memo to itself (`jobs/<job>/chief.md`). Chief writes the memo in `out.json` and `watch`
saves it; more than 40 lines are not accepted. So the conversation never grows long, and the card is never lost to compaction. "A new chief
goes on from the ledger alone" (R5) is not a special case but the normal one.

## 3. What the gate looks at

Whether the steps were passed. The shared parts as they are. `watch` keeps the gates, so chief's orders are refused like anyone else's. The
reason for a refusal becomes a new event for the next chief turn.

## 4. API

These are the orders chief leaves in `out.json`. One turn can leave several.

| Order | Meaning |
|---|---|
| `start <role> <message>`, `tell <role> <message>`, `stop <role>` | New turn, resume, end |
| `decide <kind> <what and why>`, `act <kind> <script> <undo>` | A decision, something that touches the outside |
| `ask <question>` | Ask the user |
| `exit`, `close` | Send out, close the job |
| `wait` | Wait for the next event |

For the user there are `add`, `answer`, `tell`, `stop`, `brief` and `watch`. What is said at the front desk becomes an event too and wakes the
chief of that job.

### Rules for carrying out orders

- Orders are carried out in the order they are written. When one is refused, the rest are dropped and chief is woken again with the reason.
- In one job, a role has one running turn at most. `start` and `tell` are refused for a role that is running or waiting for a limit to end.
- `close` is accepted only when the plan of a plan-only job is approved, or when the user said to drop the job. Code closes a job that went
  out: `none` and `file` together with `exit`, `pr` when it is merged or closed.
- `wait` is accepted only when there is something to wait for (a running turn, a turn waiting for a limit or outage to end, a question waiting
  for the user, an open PR) and no event is left unanswered. A failed submission, a `changes` review, a question, a CI failure and a comment
  are answered only when at least one order other than `wait` was carried out. If chief decides to do nothing, it leaves the reason with
  `decide`. The event that a turn ended well only has to be seen.
- A job has one running chief turn at most, too. Events that come in meanwhile are collected for the next turn.
- For every order, an `order` record says whether it was carried out or refused. The `session.started` of a chief turn says up to which event
  it was shown. So a `watch` that died and came back goes on with the orders that are left. This adds one kind of record, `order`, to the
  shared ones.

### Repeating and stopping

- When an order was refused, the format was wrong, or a turn ended with nothing to wait for, chief is woken again at once, two times in a
  row at most (for a wrong format this rule takes the place of section 3 of the shared parts). After that the job waits for the next event
  if there is something to wait for, and otherwise is recorded as stopped.
- A chief turn that dies or reaches the usage limit is treated exactly like a turn of a role (shared parts, sections 7 and 11).
- The chief turns one job may use in a day are limited as well (60 by default, in `policy.json`). Past that the job is recorded as stopped.

Chief is not woken for what code can do alone: a rebase without a conflict, processing a submission that was on hold.

## 5. Adding a tool

One tool file is enough. There is no condition on the chief seat either. Chief only leaves orders in a file and `watch` carries them out
outside the sandbox, so a tool inside a sandbox can be chief as well. Even when chief and the job use the same company, both wake up again
when the limit ends.

`watch` is started under the same conditions as the runner of design 2: outside a sandbox, holding a lock file. One is enough for several
jobs. Checks and turns are separate processes, so a long check of one job does not hold up another.

## 6. Flexibility

Changing the order, asking for more reviews and handling what the spec does not cover work as in design 1. Two things get narrower. **Chief
wakes up only when there is an event.** It cannot look in during a running turn because "that looks odd". And it cannot see the outcome of an
order and decide again within the same turn.

Changing the way of working means changing chief's card. The code stays the same.

## 7. The same day

| Time | A (`code`) | B (`research`) |
|---|---|---|
| 23:00 | The front desk fills in the request and shows the criteria turned into numbers. It runs `add`, and starts `watch` if it is not up. Chief wakes and orders `start plan` | Same |
| 00:00 | The plan is approved, and chief orders `start test` and `start work` together | Chief wakes after the plan, the plan review, the work and the work review, up to `exit`. The document is put in its place and the job is closed |
| 00:30 | Woken by "one check failed", it reads the output and orders `tell work` | |
| 01:00 | Woken by work's question, it orders `decide new dependency`, `tell plan` (change the plan) and `tell work` with the answer. Work goes on; only the submission is on hold | |
| 02:00 | Usage limit. `watch` waits until 05:00 and resumes the turn that was cut off. No tokens are used meanwhile | Finished |
| 06:00 | `exit` opens the PR. Woken by the CI failure, it orders `tell work`, then review and `exit` again | |
| 10:00 | `brief` from any tool: one look by the user, one decision about a new dependency | Finished job |
| 14:00 | Code checks the rebased commit and sends it out. Woken by the comments, chief hands them to work | |

Counted by these rules, A wakes chief about twenty times on this day and B about five times. That is when every review approves at once.

## 8. Requirements

| Requirement | Mark | How |
|---|---|---|
| R1 | Code | A single-turn run is enough for every seat |
| R2 | Card | The path is in chief's card |
| R3 | Code | Starts are not blocked, and chief decides what is next. Only a second turn of the same role and turns of a stopped job are refused |
| R4 | Code | When a limit is reached, code sends the job back or stops it, and wakes chief |
| R5 | Code | Chief is always new. Judgements that are not in the memo are gone |
| R14 | Card | It judges at every event |
| R21 | Partly | `watch` does the watching without tokens. The handling depends on chief's orders, and `wait` is not accepted while an event is unanswered. With the computer off, it stops until the next `brief` |
| R23 | Partly | Waits without tokens and goes on. The computer has to be on, and it was not checked yet with a real limit of the two tools |
| R25 | 1,600 lines | Chief's card is about 200 lines |

## 9. Direction for the implementation

Add `watch` (200 lines) to the shared parts: the loop that waits for events, writing the text for a chief turn, carrying out and refusing
orders, and deciding when a job has stopped.

| Order | Build | Done when |
|---|---|---|
| v2-1 | The shared parts and `watch`. Tested with a fake chief that leaves fixed orders | A job runs to the end without a model. The jobs of a chief that only says `wait`, one that repeats an order that is refused, one that dies and one with a wrong format all end up stopped. `watch` can be ended at any moment and goes on |
| v2-2 | Chief's card and two tool files | A small code job runs to the end with both tools, also with a chief from the other company |
| v3 | After the PR, `research`, the other practice jobs | As in design 1 |
| v4 | Nodes, then the vault | As in design 1 |

**Check first:** whether a fresh chief gives the right orders from `status` and the memo alone. Pick twenty moments from the day in section 7,
write `status` and the events by hand, and write down the expected orders first. Include moments after a refused order and with events that
came together. Give them to a chief in each of the two tools, and measure how many are right and how many tokens each turn costs. This can be
done before any code is written.

## 10. Weak points

- Every transition costs one chief turn, even an obvious one (the review approved, so send it out). How much was not measured.
- Every transition depends on one chief turn going well. The gates filter out wrong orders, but they still cost time and tokens.
- The path differs a little with chief's model. Only the records that passed the gates are the same.
- The front desk and the chief of the job are different sessions. What the user says arrives only as the line the front desk wrote, and
  context that is not in the memo is forgotten.

The first weak point can be reduced later, by moving only those transitions into a table that always got the same order. That brings it
closer to design 2, though, so it is decided with the user first.

**When not to choose it:** if tokens have to be saved above all, or the path must not differ at all, design 2 is better.
