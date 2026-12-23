# Recommendation: waker + evidence + test kit

[한국어](recommended.ko.md) · [Comparison](README.md) · [Shared parts](common.md)

The five designs answer different questions. This takes the best answer to each.

| Question | Answer | Why |
|---|---|---|
| Who decides what is next | [Design 5](5-waker.md): a program wakes chief, and chief decides | Keeps R3 as it is and gets through the night and usage limits. No condition on the tool in the chief seat |
| What the gate looks at | [Design 3](3-evidence.md): claims and evidence | Code, research and the work after the PR are verified in the same way |
| How to know that it is still the same with a new model | The test kit of [design 4](4-conformance.md) | When a new model comes out, nothing is rebuilt; it only takes the tests |

## Seams

Where the parts collide when they are combined, and what was decided.

| Where they collide | Decision |
|---|---|
| Who writes the ledger | Only `watch` and the commands of the front desk. Roles and chief leave `out.json` only, and chief's memo is in it |
| Kinds of record | The three of design 3 (`claims.set`, `result.fixed`, `evidence`) replace those for submissions and reviews, and `order` of design 5 is added |
| The state chief sees | `open` instead of `status` (what is open, which role can close it, what has to be there first, limits left), the memo, new events |
| What code does by itself | `run` checks, looking at `ci` and `mergeable`, a rebase without a conflict. It does these first and then wakes chief. It also wakes chief when nothing is open any more; sending out the first time is chief's `exit` |
| Number of reviews | Still two, the plan review and the work review. One work review closes `checks-ok`, the `inspect` criteria and `change-ok` together |
| Chief's orders | Those of design 5 plus `claim <name> <what to look at>`, which gives the review one more thing to look at. Adding or changing a done criterion is `tell plan` and means another plan review. Only the user removes a claim |
| Round limits | Section 7 of the shared parts. Reviews of the plan and of commits are counted separately, and an approval starts the count again. When a limit is reached, code writes `plan.returned` or `job.stopped` and wakes chief |
| The test kit | There is one implementation, so taking over a job in test 3 becomes "a job started with tool A goes on with tool B", and what test 4 breaks are the cards and tool files |
| The way to design 4 later | The gates and `open` are commands that can be called without `watch`. The kit uses only `add`, `tell`, `answer`, `stop` and the ledger |

How it runs, in one sentence: **at every event, `watch` writes the evidence, sorts out what went stale, and wakes chief for one turn with the
list of what is open.**

## Compared with what the user said

| The user said | In this design |
|---|---|
| "If we have a flow program, isn't that the same as the old flow?" | There is a program, but it does not know the path. It never stops because it met a case without a rule, and more cases do not mean more code |
| "Could that take away too much freedom?" | It blocks only where a result passes over, and at the limits. But chief wakes up only when there is an event |
| "Have each company's model look at it and build it" | **This part was not followed.** All tools share the shape of a single-turn run now, so one implementation is enough. Built per company, each would have its own bugs and the test kit would be the only safety net. Whether the idea works can be tried cheaply in step 0 below |
| Test and work at the same time in the same clone | One clone, but two folders (git worktree). There is one commit |
| No scheduled job that restarts a dead chief | Kept. But `watch` has to stay up. When it is down, `brief` says so |
| Keep the code small | 1,750 lines plus 400 for the kit. That is more than the same part of the earlier implementation (1,293 lines); it adds the work after the PR, usage limits and outages, and the staleness rule. Taken apart: design 5 alone is 1,600 lines, design 3 adds 150 |

## Order of building

| Order | Build | Done when | Estimate |
|---|---|---|---|
| 0 | Three experiments without code (below) | The user has seen the results and confirms this design | |
| v1 | The nine specs | All are `agreed` | |
| v2-1 | Ledger, making jobs, submit and exit, `open` and the staleness rule | As v2-1 of design 3 | 800 lines |
| v2-2 | Running turns and `watch`, a fake tool | As v2-1 of design 5 | 600 lines |
| v2-3 | Five cards, two tool files, `brief` | A small code job runs to the end with both tools, also when only chief is from another company | 100 lines |
| v3 | After the PR, touching things outside, `research`, the test kit | Each practice job is right two times out of three with both tools, and no gate was ever broken | 250 + 400 lines |
| v4 | Nodes, then the vault | The same practice jobs run on another machine | |

The experiments of step 0:

1. **Does a fresh chief give the right orders?** As in section 9 of design 5, but with `open` in place of `status`. Eighteen of twenty moments
   have to be right. The tokens of each turn are written down as well, because they are the biggest price of this design.
2. **Is the staleness rule right?** Go through the same day with a ledger written by hand. There must be no evidence that should have gone
   stale and none that went stale without need. This comes before writing the spec `verification`.
3. **What do the two tools leave behind at a usage limit?** It is hard to cause on purpose, so collect the output the next time it happens.
   Until then, trying again every 15 minutes is enough.

One more can be added: **does "give the model only the spec and let it build" work?** Run the "check first" of design 4 for a night. If both
companies' models build something usable, that is a reason to look at design 4 again.

If chief does not give the right orders in the first experiment, what is left is to put the table of design 2 on top of `watch`. That differs
from R3, so the user is asked first.

## How it goes into the nine specs

| Spec | What goes in |
|---|---|
| `jflow` | Roles, chief's orders, round limits, what is fixed and what is free |
| `api` | The format of `out.json`, the commands of the front desk, tool files, kinds of record |
| `verification` | Claims, what goes stale, where checks run, evidence in research jobs, the test kit |
| `jflow-pr` | Section 8 of the shared parts |
| `working-rules` | Touching things outside, kinds of decisions, how the user is reached |
| `learning`, `guards`, `skills` | Used as they are, whatever the design |
| `cards` | What has to be in the five role cards and the two kind cards (`code`, `research`). Chief's card has "how to close what is open" and the usual path |

## Weak points

- It has the weak points of both design 5 and design 3. Above all, the chief tokens per transition were not measured, and if what evidence
  leans on is written down wrongly, it fails quietly.
- Running the whole kit can take longer than a night (section 6 of design 4). Here chief also starts anew each turn, so there are more
  sessions. For a new model, run only "a small feature" and "a result with a planted defect" first.
- It does two new things at once. It is possible to build design 5 alone and change the gate to design 3 later. That throws away only about
  50 lines, but the kinds of record change, so code that reads the old ones has to stay, and the specs `api` and `verification` and chief's
  card have to be agreed again. If the change is likely, doing both from the start is cheaper.
