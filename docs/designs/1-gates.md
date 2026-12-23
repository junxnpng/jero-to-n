# Design 1: gates

[한국어](1-gates.ko.md) · [Shared requirements](requirements.md) · [Shared parts](common.md)

What matters most here: **freedom**. One long-lived chief session drives the job, and code only refuses where a result passes over.
This is the draft so far, carried on to fit the interview decisions.

## 1. Picture

```
user ⇄ chief session (lives all day)
            │  start / tell / stop / exit / decide
            ▼
         jflow command ── starts ──▶ plan, test, work, review turns
            │  ▲                         │
 gates, records └── wait: returns when something happens ◀┘ out.json
```

## 2. Who decides what is next

Chief. Code does not know the next step. `status` shows "what blocks the submission or the exit now", so chief works towards emptying
that list. It is free to change the order, ask for one more review or start more sessions.

The front desk the user talks to and the chief that drives the job are the same session. Saying "leave that, do this first" in the
middle of a job works at once. This is the only one of the five designs where that is so.

## 3. What the gate looks at

Whether the steps were passed. The submit conditions in section 4 and the exit conditions in section 8 of the shared parts, as they
are. The records are those of section 12.

## 4. API

| Command | What it does |
|---|---|
| `add` | Makes a job from a request |
| `start <job> <role> <message>`, `tell`, `stop` | Start a new turn, resume one, end one |
| `wait` | Watches all running jobs and returns when a turn ends, a PR changes or a usage limit ends. Submissions of ended turns are processed here |
| `decide`, `act`, `answer` | Record a decision, something that touches the outside (shared parts, section 9), the user's answer |
| `exit`, `close` | Send out, close the job |
| `status`, `brief` | What blocks and which limits are left; the briefing |

## 5. Adding a tool

For the roles, one tool file is enough. **The chief seat has three more conditions.**

- It must run where the network is not blocked. Processes started by chief inherit chief's sandbox.
- It must be able to call a long command again and again. `wait` returns "not yet" before the tool's command time limit, and chief
  calls it again.
- It must keep to its card after a long conversation has been compacted.

## 6. Flexibility

The widest of the five. Only `add`, submit, `exit` and `act` refuse; chief does the rest as the situation asks. In return, quality
between the gates depends on chief. If it leaves out a finding when resuming a role, or stops while waiting, code cannot prevent it.

## 7. The same day

| Time | A (`code`) | B (`research`) |
|---|---|---|
| 23:00 | Chief fills in the request and shows "easy to read" split into "no line is longer than 80 columns" (`run`) and a look by the user (`user`). With the user's yes it runs `add` and starts plan | `add` at the same time. Criteria such as "every compared item has a source" (`inspect`) |
| 00:00 | The plan review approves, and chief starts test and work together | Work hands in the document. Review opens the sources. It goes out through `file` |
| 00:30 | One check fails: `submit.failed`. Chief resumes work with the output | |
| 01:00 | Work asks for a new dependency. The setting is `decide`, so chief allows it with `decide`. The boundary changed, so the plan is updated and reviewed again | |
| 02:00 | Usage limit. **If chief is from the same company, chief stops too.** Nothing wakes it at 05:00, and it stands still until 10:00. If chief is from another company, `wait` returns at 05:00 and it goes on | Finished |
| 06:00 | (If it went on) the PR opens and CI fails. `wait` returns and chief calls work. Submit, review and `exit` again | |
| 10:00 | `brief`: one look by the user, one decision about a new dependency | Finished job |
| 14:00 | Inside `wait`, code checks the rebase-only commit and sends it out. Then the right comment is fixed and reviewed, and the rebuttal that work wrote is posted on the wrong one | |

## 8. Requirements

| Requirement | Mark | How |
|---|---|---|
| R1 | Partly | Any tool can take a role. Chief has to meet the conditions in section 5 |
| R2 | Card | The path is in chief's card. If a step is left out, submissions just stay on hold |
| R3 | Code | This design is that requirement, word for word |
| R4 | Code | When a limit is reached, code sends the job back or stops it. For a stopped job `start` and `tell` start no turn. This is the only case where a start is blocked |
| R5 | Code | A new chief goes on from `status`. Judgements that were only in chief's head are gone, though |
| R14 | Card | The widest |
| R21 | Partly | Code watches the PR, but chief has to keep calling `wait` for 7 days |
| R23 | Partly | Gets through the night only when chief and the job use different companies |
| R25 | 1,440 lines | Chief's card is about 250 lines (the earlier one had 486) |

## 9. Direction for the implementation

Add `wait` (40 lines) to the shared parts.

| Order | Build | Done when |
|---|---|---|
| v2-1 | The shared parts without the work after the PR. Tested with a fake tool that writes a fixed `out.json` | An exit without approval, a submission that touched the check files and a commit changed after approval are all refused |
| v2-2 | Chief's card, tool files for Claude and Codex | A small code job runs to the end with both tools |
| v3 | After the PR, `research`, the other practice jobs | The practice jobs leave the expected records with both tools |
| v4 | Nodes (the commands in the tool file wrapped in ssh), then the vault | The same practice jobs run on another machine |

**Check first:** run two jobs with fake role tools for eight hours and measure whether a candidate for chief stops midway, whether it
keeps to its card after compaction, and how many tokens each wake-up costs.

## 10. Weak points

- The safety of the night hangs on one session. When chief dies or reaches a limit, every job stops.
- Waiting costs tokens too, and every wake-up reads a conversation that has grown longer. How much was not measured.
- The real program is chief's card. When the model changes, so does how well the card is followed.

**When not to choose it:** if jobs should be finished while you sleep, design 2 or 5 is better. If you spend much time sitting next to
it and working together, this is the best one.
