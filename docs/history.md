---
name: history
description: The one log of what the user asked and decided and what came of it, one line per exchange and per finished step. Read it when a message arrives, when a step ends, or to list what is unfinished
status: draft
---

# History

[한국어](history.ko.md)

This decides how a trace of every job and every exchange is left, so that the user can list what they asked for, see what is
unfinished, look up why something was decided, and find the original conversation for the details.

## 1. The file

- There is one file for all projects and tools on a machine: `history/log.md` in the local clone of this repository.
  Work in another project or another clone writes to that same file.
- To find it, start at the [AGENTS.md](../AGENTS.md) that was loaded: `history/` is next to it. If that file is a link, or
  another file pointed to it, follow that to the repository first.
- Git ignores it. Never commit or push it: it also holds work from other projects.
- Never write passwords, keys or tokens in it.
- Only add lines at the end. Never change or remove an earlier line; if one was wrong, add a new line that says so.
- Add each line in a single write, because several sessions may write at the same time.
- Only the agent that talks to the user writes. Subagents and review agents do not: where a document tells them to add a
  line, they send its content to the agent that started them, and wait until it is written when the line has to come first.
- Write it in Korean. Only the step names stay in English, so that they can be searched.

## 2. The line

```text
<date time> | <job> | <step> | <what happened> | <source>
```

| Field | What to write |
|---|---|
| Date time | `YYYY-MM-DD HH:MM`, local time |
| Job | Start date and a short name, such as `1228-login-bug`. It stays the same until the job ends, also in another session. `-` when the exchange belongs to no job |
| Step | One of the steps in section 3 |
| What happened | One or two sentences. For an exchange: what the user said → what the agent did. Name the documents, links, PRs, commits and files that were asked for or used. No `\|` and no line break |
| Source | Tool, session id and machine, such as `claude:87d1a681@mac-mini`. If the session id cannot be known, `unknown` and the project folder: `codex:unknown:my-app@mac-mini`. When a [chief](chief.md) writes about another agent's work, that agent comes after `>`: `claude:87d1a681>claude:c41f09be@mac-mini` |

## 3. When to add a line

- **Every exchange:** one line for each message of the user. Add `asked` and `agreed` before the work starts, and
  every other line just before the reply ends. Leave none out, not even a request for a link or a document.
- **Every finished step:** while the agent works on its own, one line when a step ends, before the next one starts.

When an exchange is also a step, one line with the step's name is enough. When no step clearly fits, use `note`; do not force
one.

| Step | When | What to write |
|---|---|---|
| `asked` | A request came in that will not be finished in this reply | The request in one sentence, and which fields are still empty |
| `agreed` | The user confirmed the fields, or gave the answer a `waiting` job needed | The confirmed fields word for word, above all "Do not", or, when they do not fit in the line, the path of the job's file that holds them. Without a table, the goal in short. For an answer or a resume, only what was settled. When the direction changes later, add `agreed` again with the reason |
| `built` | Plan, build and tests are finished | What was made, and the test result |
| `reviewed` | One review is finished | The round, passed or blocked, and the number and gist of the findings |
| `fixed` | The findings of that review, a CI failure or PR comments are handled | What was fixed, and what was not and why |
| `pr-open` | The PR is open | The link |
| `waiting` | The work stopped, or waits for the user. While the fields are being filled in, `asked` already says so; use `note` | What it waits for |
| `chief` | A new chief started. The job is `-` | That it started, and how many unfinished jobs it took over |
| `note` | Anything else: a question, an opinion, a decision along the way, a document that was asked for | What the user said, with the reason if they gave one → what the agent did |
| `done` | The whole job is finished: the PR was merged, or, for a job without a PR, the answer or file was delivered or the direct push is in | The result in one sentence. If a PR was left out on purpose, say so. For a request finished in the same reply, no `asked` is needed: request → result, after the lines of any steps it had |
| `dropped` | The user stopped the job, or it was split into several jobs | The reason |

- A discussion or research is a job too, when it has a conclusion worth finding again. `done` holds the conclusion and
  its reason. A quick question or a request for a link is a `note`, with job `-` when it belongs to no job.
- One job has at most one PR; a PR that replaces a closed one belongs to the same job. Work that needs two PRs is two
  jobs; each gets its own name and lines, such as `1228-login-api` and `1228-login-ui`. If the split comes after
  `asked`, end the first name with `dropped`, name the new jobs in it, and in the same reply add an `asked` or
  `agreed` line for every new job.
- While a job is unfinished, a follow-up on it is not a new job. A small one is a `note`, never `done`.
- After a job is finished, more work on it is a new job when its PR was merged; the first line names the old job. A job
  without a PR keeps its name and gets a new `asked` or `agreed`.
- Keep the user's words close to how they said them. Do not add a reason they did not give.

## 4. Reading it

- A job is unfinished when its last line, not counting `note`, is neither `done` nor `dropped`. Lines with job
  `-` are not jobs.
- When the user asks what is left, list the unfinished jobs with their last step, what they wait for, and a later
  `note` if there is one. If an unfinished job has a `pr-open` line, check the latest such PR first. If it was
  merged, add `done`; if it was closed without a merge, ask the user what to do with the job.
- For more detail, open the conversation named in the source.

## Limits

- An agent that forgets a line leaves a gap. A hook can take over once the format has settled.
- The log is only on that machine and has no backup in git. Deleting the clone, or cleaning ignored files, deletes it.
- Tools delete old conversations after a while. After that only the log is left.

## Open questions

- How to join the logs of several machines.
