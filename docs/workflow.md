---
name: workflow
description: How a job is handed over, done, verified and delivered. Read it when starting a job with any tool or model
status: agreed
covers:
  - scripts/check-json.sh
---

# How I work

[한국어](workflow.ko.md)

How one job goes from a request to a delivered result.

**Confirm the fields → one worker plans, builds and tests → a new agent without that context reviews → fix and review again
until nothing blocks → deliver, with or without a PR**

Several jobs through one session, with a log of them: [chief](chief.md).

## 1. Handing over

A job is anything the user asks to have made, changed, run or researched. A question that one reply answers is not.

1. Fill in the fields from the request, the conversation and the code.
2. Show all of them and ask for the empty or unclear ones at once.
3. Show the final version and get it confirmed.
4. Go on to the review without asking again, except where sections 2 to 4 say to ask.

| Field | What to write |
|---|---|
| Target | Repository and base branch, or the material and its scope |
| Goal and reason | What should be different, and why |
| Done criteria | Sentences that a number or a yes/no settles. For a qualitative one, propose a target |
| Risk | The harm if it goes wrong: low, normal or high, and why. The table in section 4 of [verification](verification.md) settles it |
| Do not | What must not be touched |
| Exit | An answer, a file, a PR, or a direct push to the base branch |
| Allowed | sudo, writing to outside systems, new dependencies and so on |

- A job of a line or two needs only a clear goal and a way to check it: no table, no confirmation.
- A job that changes a repository ends in a PR unless the user says otherwise. If the user said not to open one, only change
  the files, and commit or push only when ordered.
- For an open request ("let's improve this"), look into it first, choose the goal and the done criteria, and fill in the fields.
  Do not start by asking the user to pick from options.

## 2. Doing the job

- One worker plans, builds and tests; handing over loses context. Without a [chief](chief.md), the session that talks to the
  user is the worker. Only for a high-risk job does another agent first write tests from the done criteria alone.
- Say in a sentence or two what you will do, then start.
- Show a plan and wait for approval when the job is hard to undo, the user has to choose a direction, or it needs several
  PRs ([git](git.md) section 1). The same agent then builds it.
- A plan says, in short: changes per file, tests and how to run them, risks, and the check for each done criterion.
- Skills for each stage: [skills](skills.md). Using subagents for research or parallel parts is the worker's choice.
- Change done criteria only after asking the user.
- Keep what will be needed later with the job's file or where the user said, not only in a temporary folder. Say where.

### Files that agents share

| What | Format |
|---|---|
| What agents keep for each other or hand over: the job's file, review requests and answers, reports, runs, machines, permissions, names of secrets | JSON, in English. One thing is a `.json` file. A list that grows is a `.jsonl` file, one object per line |
| Text to read, such as a plan or research notes | Markdown that starts with YAML frontmatter: at least `name` and `description` |

- The document about a file shows its fields and says which may be missing. Use exactly those. Where there is nothing to write,
  put an empty list or text, in `run.json` the word `"none"`.
- Copy the user's words in the language the user wrote them in. Show the user the content in Korean, not the JSON.
- After every change run `scripts/check-json.sh <file>`, next to the [AGENTS.md](../AGENTS.md) that was loaded, and fix what it
  reports. Only the log has its own script ([history](history.md)).
- A message to another agent is a sentence or two with the path of the file. What the other needs for its work is in the file.

### Jobs that another session may continue

- **Job's file:** for a long job, and for every job a chief hands over, write `job.json`, so that any other model or tool can
  continue from it alone. `fields` holds the confirmed fields of section 1. Update it after every step, because a usage
  limit gives no warning. Say where it is.

  ```json
  {
    "job": "1228-login-bug",
    "updated": "2026-12-28 14:30",
    "fields": {
      "target": "my-app, base main",
      "goal": "Stay logged in when the token expires, because what was typed is lost now",
      "done_criteria": ["Login works after the token expires"],
      "risk": {"level": "high", "why": "authentication"},
      "do_not": ["Change the login page"],
      "exit": "PR",
      "allowed": []
    },
    "decided": ["Renew the token on the server: the browser must not hold the key"],
    "finished": ["plan", "fix in auth/session.go"],
    "left": ["review", "PR"],
    "waiting_for": [],
    "notes": ["worker: claude:5e6f7a8b"]
  }
  ```

  | Field | What to write |
  |---|---|
  | `decided` | What was decided and why, also the options that were not chosen |
  | `finished`, `left` | The steps, in order |
  | `waiting_for` | Open questions and permissions |
  | `notes` | All else another session needs: ids of agents, a running process with its machine and log, a changed system setting with its old value, a script that was run and its result, a lesson |

- **Usage limit:** wait until it ends, then go on in the same session. If that takes more than a day, the user decides
  whether to wait or to change to another model or tool.
- **When another session takes over:** it reads the job's file and writes into it which session it took over from.
  Without a file it uses the working copy, and asks about the rest.
- **Coming back after a stop:** read the job's file first, or look at the working copy when there is none. If another
  session went on with the job after you, stop and tell the user.

### Documents and the code they describe

A document and its implementation (design and code, guide and tool, rule and skill) are kept in step.

- **The link is kept only in the document,** as the paths it describes, in the repository's own way. Without one: in the
  user's repositories use the `covers` field of [docs/README](README.md), or a line with the paths when there is no
  frontmatter, added when the job writes or changes the document anyway. In other repositories add nothing.
- **Before a change, find the other side.** For code, search the documents for its path and the names and values that change.
  For a document, open what it covers.
- **Change both in the same job,** and in the same commit when there is one. This is part of the job, not an extra change.
  Update only what the change made untrue, also a moved path.
- **Write something new only when the user has to know it to use the result:** a new feature, command or setting, or a changed
  way of using it. Add it to the README or another existing document before making a new file. "The documents say how to use
  it" is then a done criterion. A change that is only internal needs no document.
- Ask the user first when the change makes an `agreed` document untrue, or when the part the job touches already disagreed
  before the job. Until the user decides, an `agreed` document is right.
- If the other side cannot be changed now (another repository, someone else's text, ruled out for this job), tell the
  user.

## 3. Verifying and reviewing

The worker that built the result goes on to verify it; only the review needs a new agent. Neither replaces the other, and an
approved plan replaces neither.

- **Verify:** the worker checks every done criterion and leaves evidence: [verification](verification.md), which also says
  when the review may be skipped.
- **Review:** a new agent without the context, on a higher model, looks for what is wrong: [review](review.md).

## 4. What to decide and what to ask

| Situation | What to do |
|---|---|
| Can be undone, and [guards](guards.md) asks for no permission | Decide, do, report. Before a change to the system, make a way back |
| Cannot be undone, or others will see it | Only when the user ordered or allowed it. Otherwise prepare it and show it |
| Someone else's text has to be changed or deleted | Skip it and ask later |
| The user has called this kind of decision important | Ask |
| Not covered here | Decide without breaking another rule, and report the decision |

- An order is permission for that job only. What needs more permission is skipped and asked for later, as section 3 of
  [guards](guards.md) says.
- Ask about a message the user just sent at once, at any hour.
- While the user is away (the agent works alone), ask right away only from 10:00 to 18:00 local time. Otherwise
  go on with what needs no answer and put the questions first in the next report. A skipped permission is not such a
  question: it is asked for once, after the rest is done.

## 5. Briefing

When the user says "briefing", tell them what happened since the last one, from the log or the jobs' files, in this order:
questions that need an answer, stopped jobs, decisions the agent made, things for the user to check, finished jobs. Leave out
what is empty.

## 6. Learning, and what is put off

Two files in this folder hold what is not decided yet, one JSON object per line. Write in English and tell the
user about it in Korean.

| File | What goes in | Fields |
|---|---|---|
| `lessons.jsonl` | A mistake that repeats, or a similar thing the user says twice | `since` (`YYYY-MM-DD`), `what`, `times` (a number), `proposal`: a rule in a document, a skill or a blocking hook |
| [pending.jsonl](pending.jsonl) | A decision about this way of working that the user puts off, or an idea the user likes without ordering it | `since`, `what`, `options`, `recommended` (empty when there is none), `ask_again`: when to ask again |

- Only the agent that talks to the user writes them. A worker puts what it noticed into its report.
- When a lesson is there already, raise `times` instead of adding a line. Create the file when it does not exist.
- Raise the lessons in the briefing and decide with the user. Look through `pending.jsonl` then too, and ask again where the
  time in `ask_again` has come. Name a time that is noticed: a date, the next briefing, or setting up a tool.
- After every change run `scripts/check-json.sh` on the file.
- Once something is decided, change the document it belongs to and remove the line. When the user puts a lesson off, move it to
  `pending.jsonl`.
- Both files are public: no names of companies, projects, jobs, machines, services or tokens, and nothing that shows what a
  company works on. When a lesson makes no sense without that, keep it in the job's file and tell the user. Do the same where
  this repository is a company's copy, which is not edited ([compartments](compartments.md) section 1).
- A new line stays uncommitted. The next job that changes this repository takes the new lines along. With a chief, the chief
  names them when it hands that job over.
- What is open in one document only stays in its "Open questions", and what is open in one job in the job's file.
- Hooks are only for what keeps being broken although it is written down. The rules of [guards](guards.md) are the exception:
  as its section 4 says, the tool blocks them from the start.

## Limits

- This only instructs. It cannot stop an agent that skips a step.
- Nothing wakes a session that stopped at a usage limit or an outage.
