# Five designs for jflow

[한국어](README.ko.md)

These are proposals that solve the same requirements from different angles. Once one is chosen, `docs/specs/` is written from it and this
folder is deleted. They say how to build it, so unlike the specs they contain names of tools and results of experiments.

This page alone is enough to choose. Details are in the design documents, what all five share is in the [shared parts](common.md), and the
interview decisions are in the [shared requirements](requirements.md) (the R numbers).

## Three questions

There are really three things to choose, and the answers can be combined.

| Question | Answers |
|---|---|
| Who decides what to do next | A long-lived chief session (**1**), a program that knows the path (**2**), a one-turn chief woken by a program (**5**) |
| What the gate looks at before something goes out | Whether the steps were passed (1, 2, 4, 5), whether every claim has evidence for the result as it is now (**3**) |
| Who builds the implementation | One implementation with a tool file per tool (1, 2, 3, 5), each company's own model (**4**) |

| Design | What matters most | When not to choose it |
|---|---|---|
| [1. Gates](1-gates.md) | Freedom | When jobs should be finished while you sleep |
| [2. Runner](2-runner.md) | Running the same way with any model | While the way of working still changes often |
| [3. Evidence](3-evidence.md) | Verification | When almost everything is a small code change |
| [4. Spec and tests](4-conformance.md) | Not designing again | While the tools are as alike as they are now |
| [5. Waker](5-waker.md) | Chief decides, and jobs get through the night | When tokens have to be saved above all |

## Comparison

Design 3 does not say who decides what is next, so it is used together with 1, 2 or 5. "By choice" in the table means that it follows that
design.

| | 1 Gates | 2 Runner | 3 Evidence | 4 Spec and tests | 5 Waker |
|---|---|---|---|---|---|
| Does chief decide what is next (R3) | Yes | No, usually the table | By choice | Written in the spec, cannot be checked | Yes |
| Changing direction by talking during a job | Works at once | Only fixed orders work | By choice | Depends on the implementation | Wakes chief and passes it on |
| The night and usage limits (R23) | Only when chief is from another company* | Gets through* | By choice | Depends on the implementation | Gets through* |
| Tools that can be chief (R1) | Needs network, long waits, keeping to the card after compaction | All | By choice | That implementation's company | All |
| Situations the spec does not cover (R14) | Steps in at any time | Only when not in the table | By choice | Depends on the implementation | At every event |
| When the commit changes | Reviewed again | Reviewed again | Reviewed again. In a research document only the changed section | Reviewed again | Reviewed again |
| When the plan or a criterion changes | The commit is submitted and reviewed again | The commit is submitted and reviewed again | Only evidence that leaned on what changed is looked at again | The commit is submitted and reviewed again | The commit is submitted and reviewed again |
| Uses new features of a tool deeply | No | No | No | Yes | No |
| How gaps in the spec are found | In use | In use | In use | By comparing two implementations | In use |
| To change the way of working | Card | Code | Card, one line of claims | Spec and implementations | Card |
| When a new tool comes out | Tool file, check the chief conditions | Tool file | Tool file | Have it built and tested | Tool file |
| Tokens while waiting | Yes | None | By choice | Depends on the implementation | None |
| Tokens for moving on | A conversation that grows | Almost none | By choice | Depends on the implementation | One chief turn |
| What stays up | The chief session | One process per job | By choice | Depends on the implementation | One process |
| Code (estimate) | 1,440 lines | 1,670 lines | 1,550 lines + 40 to 270 for what drives it | 1,000 lines + kit 700 + up to 500 per implementation | 1,600 lines |

\* The computer has to be on. What the two tools (Claude Code and Codex CLI) leave behind at a usage limit was not checked yet.

**Size is not a good reason to choose.** 1,400 lines are shared parts that 1, 2, 3 and 5 all need, and the differences are the 40 to 270
lines on top. The earlier implementation (branch `jflow-any-engine`) without nodes and statistics had 1,293 lines, and it had neither the
work after the PR nor usage limits.

## Recommendation

**The waker of 5 + the evidence of 3 + the test kit of 4.** 1,750 lines plus 400 for the kit. How the collisions were solved and the order of
building are in the [recommendation](recommended.md).

- Chief always decides what is next. The program does not know the path, so rules do not pile up as they did in the first jflow.
- It gets through the night and usage limits without tokens, and both chief and the jobs can use any company's tool.
- Code, research and the work after the PR are confirmed in the same way.
- **The idea "each company's model looks at the spec and builds it" was not followed.** There is one implementation, and only the tool file
  changes. The spec and the test kit stay, so design 4 is still possible later.
- The price is one chief turn each time the job moves on. That is about twenty a day for a small code job; how many tokens that is gets
  measured before any code is written.

The second choice is design 5 alone (1,600 lines). The gate can be changed to design 3 later, but two specs and the kinds of record change
with it.

## To settle while choosing

| Question | Recommendation |
|---|---|
| May one program stay up all the time | Yes. Unlike a scheduled job (R24) it does not start by itself with the computer, and `brief` says so when it is down |
| May code commit instead of the roles | Yes. Some tools' sandboxes block commits, and the check files do not get mixed up with the work |
| May test and work have separate folders | Yes. There is still one clone and one commit |
| May check commands run outside the sandbox | Yes. Installing dependencies needs the network. It means that code written by a role runs with the user's rights |

## Looked at and dropped

| Option | Why it was dropped |
|---|---|
| **Files and git only**: no program; a local git repository refuses a push that does not meet the conditions | Refusing works well. But nothing waits through a usage limit and goes on, so it does not get through the night. The checks run inside the sandbox of the session that pushes, so installing dependencies is blocked, and nobody can tell who pushed, so work could change the checks |
| **An MCP or ACP server**: talk to every tool over a fixed protocol | A single-turn run is enough. In ACP, Codex and Claude go through separately made adapters. If it becomes necessary, only the part that runs turns changes |
