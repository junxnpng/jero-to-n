# Shared requirements

[한국어](requirements.ko.md)

All five designs have to meet these. They are the decisions from the interview. A sentence that was not discussed there and was kept
from the earlier draft is followed by `(draft)`. `docs/specs/jflow.md` was written before the interview; where it differs, this
document is right.

## Goal

Whatever company's model and tool is used, the way of working stays the same, and any kind of job is tested and verified accurately.
Nothing is rebuilt each time a new model comes out.

Three things the user said serve as the yardstick for choosing (translated):

- "Models keep being updated, so I never know what environment I will use, but I wanted to keep at least the workflow."
- "It would be good if code refused things, but could that take away too much freedom?" and "If we have a flow program, isn't that the
  same as the old flow?"
- "I think it should be: fix only the overall concept, and have each company's model look at it and build it."

## Flow

| # | Requirement |
|---|---|
| R1 | Runs with any company's tool. One job uses one company's tool; chief can be anything. Whether two set-ups behave the same is judged by the ledger records of practice jobs, not by text (draft) |
| R2 | The roles are chief, plan, test, work and review. The path is plan → plan review → test and work at the same time → work review → exit. Test and work use the same clone, and there is one commit |
| R3 | Code does not block the **start** of a step. It blocks only where a result **passes over**. Submitting needs an approved plan and submitted checks; the exit needs an approved review. Chief decides what to do next |
| R4 | Limits: 4 reviews per step, 3 failed submissions in a row, 1 return to the plan, 2 restarts per step, 2 CI fixes. When work reviews or failed submissions pass the limit, the job goes back to the plan. When plan reviews, restarts or CI fixes pass it, or the job was already sent back once, only that job stops |
| R5 | All state is in the ledger. Lines are only added; kinds of record can be added but never change their meaning. A job closed more than 30 days ago keeps one summary line and moves to an archive file. A new chief goes on from the ledger and the job folder alone (draft) |

## Handing over a job

| # | Requirement |
|---|---|
| R6 | A request has six fields: target (repository and base, or material and scope), goal, done criteria, what not to do, exit, and what is allowed (sudo, writing outside and so on). Chief fills them in first from the code and the conversation and asks back once, only about what is empty or unclear. The job starts when all are filled. Kind, skipped steps and the tool are written down at the same time |
| R7 | Done criteria are written so that a number or a yes/no decides them. For a criterion about quality, chief sets a fitting target and shows it at registration. Plan decides how each is checked |
| R8 | The user chooses at registration to skip the plan, to skip the test, or to do the plan only (draft). The work review cannot be skipped. Kinds are `code` and `research`; exits are `none`, `file` and `pr` |

## Verification

| # | Requirement |
|---|---|
| R9 | Before the work, each done criterion gets a way of checking; at the end there is evidence for it. The ways are `run` (code runs a command), `inspect` (review opens the evidence) and `user` (the user looks). The results are `pass`, `fail` and `not checked` |
| R10 | A new `run` check is also run once on the state before the work, and the result is kept. Test and work run at the same time, so this shows whether the check can really fail |
| R11 | A session does not review what it made and does not change submitted checks. Only exactly the approved result goes out. When the boundary or the done criteria of an approved plan change, it starts again from the plan review (draft) |
| R12 | A review can block for four reasons: an unmet criterion, a new defect, a change nobody asked for, a check that cannot be trusted. Other remarks are only written down |
| R13 | A `user` criterion does not hold a job up. In working hours it is asked at once; otherwise it stays `not checked` and goes on the briefing list |

## Flexibility

| # | Requirement |
|---|---|
| R14 | Chief handles a situation the spec does not cover by itself, as long as it breaks no other requirement here, records it as `decided` and reports it |
| R15 | Something that can be undone (sudo included, when it can be undone) is done after making a backup or an undo script. Something that cannot be undone, or that others can see, is done only when the user ordered or allowed it; otherwise chief only prepares the script and shows it. An order is a permission for that job only |
| R16 | Changing or deleting something the user did not write is skipped, and done later after asking |
| R17 | Chief's decisions have kinds (sudo, new dependency, writing outside and so on), and each kind is `decide` or `ask`. A kind the user calls important in a briefing is asked from then on. Chief can only propose to loosen a kind |
| R18 | Questions are asked at once only in working hours. Working hours are a personal setting and not in the spec |
| R19 | The briefing happens when the user calls for it. Its order: questions that need an answer, stopped jobs, chief's decisions, things to look at, finished jobs |
| R20 | When a mistake is repeated or the user says something similar twice, it is collected in an md file and brought up in the briefing. Whether it becomes a rule, a skill or a forbidden action is decided with the user |

## After the PR is open

| # | Requirement |
|---|---|
| R21 | Fixing CI failures, handling reviewers' comments and rebasing are automatic. Replies, including rebuttals, are posted at once and reported later. Only comments by people with write access are handled, and a request that changes the done criteria goes to the user. After a rebase with a conflict it is reviewed again; without a conflict and with the same change, only the checks run again. When nothing changes for 7 days, it stops and tells the user |
| R22 | The user always does the merge |

## When a tool stops

| # | Requirement |
|---|---|
| R23 | On a usage limit or an outage of the tool, wait until it ends and go on with the same company. Moving to another company happens only when the user says so, and goes on from the ledger and the job folder |
| R24 | There is no scheduled job that restarts a dead chief |

## Order of building

| Stage | Done when |
|---|---|
| v1 | All nine documents are `agreed`: `jflow`, `api`, `verification`, `jflow-pr`, `working-rules`, `learning`, `cards`, `guards`, `skills` |
| v2 | One small code job runs to the end with the tools of two companies |
| v3 | The other practice jobs and the work after the PR run |
| v4 | Running on other machines (nodes), then the vault exit (a personal notes repository) |

The first version has no statistics.

## Size and forbidden actions

| # | Requirement |
|---|---|
| R25 | The code stays small. Earlier implementations: about 8,000 lines in the first jflow, 160 in jflow3, about 1,600 in the latest jflow |
| R26 | No role does a forbidden action. The list is in `guards`, and hooks block them too where the tool supports it (draft) |

## The same day

Each design describes how it gets through this day, so that they can be compared.

| Time | What happens |
|---|---|
| 23:00 | The user hands over two jobs and goes to sleep. A is a `code` job that adds `--json` output to a small CLI and opens a PR; one of its criteria is "the output is easy to read" (`user`). B is a `research` job that compares two libraries and leaves a document |
| 00:30 | A `run` check fails in A's first submission |
| 01:00 | A's work says it needs a new dependency that is not in the plan. The user's setting for new dependencies is `decide` |
| 02:00 | The tool reaches its usage limit. It ends at 05:00 |
| 06:00 | A's PR opens and CI fails. The CI of this repository has a check that does not exist locally |
| 10:00 | The user calls for the briefing |
| 14:00 | A reviewer leaves two comments. One is right and one is wrong. The base has moved too, and a rebase is needed |

## How to read the requirement tables

Each design says in one of four ways how it meets a requirement.

| Mark | Meaning |
|---|---|
| Code | Code makes sure of it, even when a model does something wrong |
| Card | It is in the role instructions and the model follows them. A violation only shows up in the records or the review |
| Partly | There is a condition, or a case that is not covered |
| Different | It is done differently from what was decided |

For R25 (size) the estimated number of lines takes the place of a mark. What is the same in all five is written once, at the end of the
[shared parts](common.md).

## What was checked about the tools

These are the facts the designs rely on. "Tried it" means a short experiment in a temporary folder outside this repository.

| Fact | How it is known |
|---|---|
| Claude Code and Codex CLI can both run a single turn and exit, continue the same conversation by session name, and leave the result in a file | Tried it |
| Codex's `workspace-write` sandbox blocks the network and keeps `.git` read-only. Committing works when the repository's `.git` is added as a writable folder | Tried it |
| In both tools, a process that a session starts and detaches lives on after the session ends. If it was started inside the sandbox, its network stays blocked | Tried it |
| `git patch-id` cannot tell whether something is the "same change". It calls two changes the same when only indentation differs, even if behaviour changed, and calls a clean rebase different when the base changed lines nearby. Replaying the old commit on the new base with `git merge-tree` and comparing the result is right in both cases | Tried it |
| What a single-turn run leaves behind when it reaches the usage limit | **Not known yet** |
| Gemini CLI and OpenCode can run a single turn too. For free and Google One users Gemini CLI was replaced by Antigravity CLI on 2026-06-18 | [Gemini docs](https://geminicli.com/docs/cli/headless), [OpenCode docs](https://opencode.ai/docs/cli.md) |
| Dozens of agents are listed for the Agent Client Protocol (ACP). Codex and Claude go through separately made adapters | [ACP list](https://agentclientprotocol.com/get-started/agents.md) |
| `SKILL.md` is an open format that several companies' tools read. Claude Code also reads `AGENTS.md` directly under certain conditions | [Agent Skills](https://agentskills.io/home.md), [Claude Code docs](https://code.claude.com/docs/en/memory) |
| Codex skips a hook until a person has marked it as trusted. Its documentation says itself that hooks are not a complete enforcement boundary | [Codex hook docs](https://learn.chatgpt.com/docs/hooks.md) |
