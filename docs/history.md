---
name: history
description: The one log of what the user asked and decided and what came of it, one line per exchange and per finished step. Read it when a message arrives, when a step ends, or to list what is unfinished
status: draft
---

# History

[한국어](history.ko.md)

One log, so that the user can see what was asked, what is unfinished and why something was decided, and find the original
conversation.

## 1. The file

- `history/log.md` in the local clone of this repository: one file for all projects, clones and tools on a machine.
- To find it, start at the [AGENTS.md](../AGENTS.md) that was loaded: `history/` is next to it. If that file is a link, or
  another file pointed to it, follow that first.
- Never commit or push it: it holds work from other projects. No passwords, keys or tokens in it.
- Only add lines at the end, each in a single write, because several sessions may write at once. Never change or remove a
  line; correct it with a new one.
- Only the agent that talks to the user writes. Other agents send the line's content to the agent that started them, and wait
  until it is written when the line has to come first.
- Write in Korean; step names stay in English.

## 2. The line

```text
<date time> | <job> | <step> | <what happened> | <source>
```

| Field | What to write |
|---|---|
| Date time | `YYYY-MM-DD HH:MM`, local time |
| Job | Start date and a short name, such as `1228-login-bug`. Unchanged until the job ends, also in another session. `-` for no job |
| Step | One of section 3 |
| What happened | One or two sentences. For an exchange: what the user said → what the agent did. Name the documents, links, PRs, commits and files asked for or used. No `\|`, no line break |
| Source | Tool, session id, machine: `claude:87d1a681@mac-mini`. Id not known: `codex:unknown:my-app@mac-mini`, with the project folder. A [chief](chief.md) adds the agent whose work it is after `>`: `claude:87d1a681>claude:c41f09be@mac-mini` |

## 3. When to add a line

- **Every message of the user:** one line, also for a request for a link or a document. `asked` and `agreed` go in before the
  work starts, all others just before the reply ends.
- **Every step that ends** while the agent works on its own, before the next one starts.
- An exchange that is also a step gets one line, with the step's name. When no step clearly fits, use `note`.
- Stay close to the user's words. Do not add a reason they did not give.

| Step | When | What to write |
|---|---|---|
| `asked` | A request that will not be finished in this reply | The request in one sentence, and the fields still empty |
| `agreed` | The user confirmed the fields, or gave the answer a `waiting` job needed | The confirmed fields word for word, above all "Do not", or, when they do not fit, the path of the job's file that holds them. Without a table, the goal. For an answer or a resume, what was settled. Again, with the reason, when the direction changes |
| `built` | Plan, build and tests are finished | What was made, and the test result |
| `reviewed` | One review is finished | The round, passed or blocked, number and gist of the findings |
| `fixed` | Review findings, a CI failure or PR comments are handled | What was fixed, what was not and why |
| `pr-open` | The PR is open | The link |
| `waiting` | The work stopped, or waits for the user. While fields are being filled in, use `note` instead | What it waits for |
| `chief` | A new chief started. Job `-` | That it started, and how many unfinished jobs it took over |
| `note` | Anything else: a question, an opinion, a decision along the way, a document asked for | What the user said, with their reason → what the agent did |
| `done` | The whole job is finished: the PR was merged, or, without a PR, the answer, file or direct push was delivered | The result in one sentence, and that a PR was left out if on purpose. A request finished in the same reply needs no `asked`: request → result, after the lines of its steps |
| `dropped` | The user stopped the job, or it was split | The reason |

**What counts as one job**

- A discussion or research with a conclusion worth finding again is a job; `done` holds the conclusion and its reason. A quick
  question or a request for a link is a `note`.
- One job has at most one PR, or one that replaces a closed one. Work that needs two PRs is two jobs, such as
  `1228-login-api` and `1228-login-ui`. When it is split after `asked`, end the first with `dropped`, naming the new jobs, and
  add an `asked` or `agreed` line for each in the same reply.
- A follow-up on an unfinished job belongs to it. A small one is a `note`, never `done`.
- More work on a finished job: with a merged PR it is a new job, whose first line names the old one. Without a PR it keeps its
  name and gets a new `asked` or `agreed`.

## 4. Reading it

- A job is unfinished when its last line, not counting `note`, is neither `done` nor `dropped`. Job `-` does not count.
- When the user asks what is left, list the unfinished jobs: last step, what they wait for, a later `note`. For one with a
  `pr-open` line, check the latest PR first: merged → add `done`; closed without a merge → ask the user.
- For details, open the conversation named in the source.

## Limits

- A forgotten line leaves a gap. A hook can take over once the format has settled.
- The log has no backup. Deleting the clone, or cleaning ignored files, deletes it.
- Tools delete old conversations after a while. Then only the log is left.

## Open questions

- How to join the logs of several machines.
