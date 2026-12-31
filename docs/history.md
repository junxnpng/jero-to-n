---
name: history
description: The chief's log of what the user asked and decided and what came of it, one line per exchange and per finished step. Read it as the chief, before the first line, or to list what is unfinished
status: agreed
covers:
  - scripts/log.sh
  - scripts/test-log.sh
---

# History

[한국어](history.ko.md)

The [chief](chief.md)'s log, so that the user can see what was asked, what is unfinished and why something was decided, and
find the original conversation.

## 1. The file

- `~/chief/history/log.jsonl`: one file for all projects and tools on a machine, one JSON object per line.
- Only the [chief](chief.md) writes it. Other agents report to the chief, and a session without a chief keeps no log.
- Never commit or push it: it holds jobs from all projects. No passwords, keys or tokens in it.
- Only add lines at the end. Never change or remove a line; correct it with a new one.
- Write in English. When the wording matters, quote the user's words as they were said. Tell the user about it in Korean.

## 2. The line

`scripts/log.sh`, next to the [AGENTS.md](../AGENTS.md) that was loaded, adds a line with the present time and refuses a wrong
one. From another folder, use its full path. Do not write the JSON by hand. `-` as the text reads it from the standard input,
so that quotes in it do no harm:

```bash
scripts/log.sh --branch my-app:fix/1228-login-bug 1228-login-bug pr-open claude:1a2b3c4d@mac-mini - <<'EOF'
Opened https://github.com/example/my-app/pull/12. User: "리뷰 통과하면 올려" → review passed in round 2
EOF
```

| Field | What to write |
|---|---|
| `time` | `YYYY-MM-DD HH:MM`, local time. The script fills it in |
| `job` | Start date and a short name in small letters, digits and hyphens, such as `1228-login-bug`. Also the name of the job's folder, and the whole or a part of the branch's name ([git](git.md) section 1). Unchanged until the job ends, also with another chief. `-` for no job |
| `step` | One of section 3 |
| `branch` | Repository and branch: `my-app:fix/1228-login-bug`. Once the branch exists, on `built` and `pr-open`, and again when it changes |
| `what` | One or two sentences. For an exchange: what the user said → what the agent did. Name the documents, links, PRs, commits and files asked for or used |
| `source` | Tool, session id, machine: `claude:1a2b3c4d@mac-mini`. Id not known: `codex:unknown:my-app@mac-mini`, with the project folder. Add the agent that did the job after `>`: `claude:1a2b3c4d>claude:5e6f7a8b@mac-mini` |

## 3. When to add a line

- **Every message of the user:** one line, also for a request for a link or a document. `asked` and `agreed` go in before the
  job starts, all others just before the reply ends.
- When a reply was cut off before its line was written, the next reply writes that line first.
- **Every step that ends:** one line, as soon as the worker reports it. The worker does not wait for the line.
- An exchange that is also a step gets one line, with the step's name. When no step clearly fits, use `note`.
- When one of several options was chosen, also write the options that were not, and why. If that is long, write it into the
  job's file and give the path.
- Do not add a reason the user did not give.

| Step | When | What to write |
|---|---|---|
| `asked` | A request that will not be finished in this reply | The request in one sentence, and the fields still empty |
| `agreed` | The user confirmed the fields, or gave the answer a `waiting` job needed | The confirmed fields word for word, above all "Do not", or, when they do not fit, the path of the job's file that holds them. Without a table, the goal. For an answer or a resume, what was settled. Again, with the reason, when the direction changes |
| `built` | Plan, build and tests are finished | What was made, and the test result |
| `reviewed` | One review is finished | The round, passed or blocked, number and gist of the findings |
| `fixed` | Review findings, a CI failure or PR comments are handled | What was fixed, what was not and why |
| `pr-open` | The PR is open | The link |
| `waiting` | The job stopped, or waits for the user. While fields are being filled in, use `note` instead | What it waits for |
| `chief` | A new chief started. Job `-` | That it started, and how many unfinished jobs it took over |
| `note` | Anything else: a question, an opinion, a decision along the way, a document asked for | What the user said, with their reason → what the agent did |
| `done` | The whole job is finished: the PR was merged, or, without a PR, the answer, file or direct push was delivered | The result in one sentence, and that a PR was left out if on purpose. A request finished in the same reply needs no `asked`: request → result, after the lines of its steps |
| `dropped` | The user stopped the job, or it was split | The reason |

**What counts as one job**

- A discussion or research with a conclusion worth finding again is a job; `done` holds the conclusion and its reason. For a
  discussion this holds in the log only: it needs no fields and no review. A quick question or a request for a link is a `note`.
- One job has at most one PR; a PR that replaces a closed one belongs to the same job. A request that needs two PRs is two
  jobs, such as `1228-login-api` and `1228-login-ui`. When it is split after `asked`, end the first with `dropped`, naming
  the new jobs, and add an `asked` or `agreed` line for each in the same reply.
- A follow-up on an unfinished job belongs to it. A small one is a `note`, never `done`.
- More work on a finished job: with a merged PR it is a new job, whose first line names the old one. Without a PR it keeps its
  name and gets a new `asked` or `agreed`.

## 4. Reading it

- A job is unfinished when its last line, not counting `note`, is neither `done` nor `dropped`. Job `-` does not count. The
  command below lists them.
- When the user asks what is left, list the unfinished jobs: last step, what they wait for, a later `note`. For one with a
  `pr-open` line, check the latest PR first: merged → add `done`; closed without a merge → ask the user.
- Decisions about this way of working that the user put off are not in this log but in [pending.jsonl](pending.jsonl).
- For details, open the conversation named in the source.

```bash
jq -nrR '[inputs | fromjson?] | map(select(.job != "-" and .step != "note")) | group_by(.job) | map(last)
  | .[] | select(.step != "done" and .step != "dropped") | "\(.job)  \(.step)  \(.what)"' ~/chief/history/log.jsonl
```

## Limits

- A run of the script that was killed leaves the folder `log.jsonl.lock` behind, and later lines are refused until it is
  removed. The message says so.
- A forgotten line leaves a gap. A hook can take over once the format has settled.
- The log has no backup. Deleting `~/chief` deletes it.
- Tools delete old conversations after a while. Then only the log is left.

## Open questions

- How to join the logs of several machines.
