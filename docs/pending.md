---
name: pending
description: What is not decided yet about this way of working, and ideas for making it better. Read it when changing these documents or setting up a tool, and when the user puts such a decision off
status: draft
---

# Not decided yet

[한국어](pending.ko.md)

Decisions the user put off, and directions this repository can grow in.

- Add a row when the user puts a decision about this way of working off, or likes an idea without ordering it. It goes in with
  the next change to this repository.
- When the time in the last column comes, ask again. Once it is decided, change the document it belongs to and remove the row.
- What is open in one document only stays in that document's "Open questions". What is open in one job stays in the job's file.
- This repository is public: no names of machines, services or tokens here.

| Since | What | Options, and what is recommended | When to ask again |
|---|---|---|---|
| 2026-12-29 | Adding the skills themselves as `skills/` | A commit of its own after the documents are reviewed. Only the time is open | When all documents are reviewed |
| 2026-12-30 | Testing whether models really read the documents the table in [AGENTS.md](../AGENTS.md) names | About 30 runs in a temporary repository (recommended), or no test | When all documents are reviewed |
| 2026-12-30 | A hook that shows the unfinished jobs when a session starts | Add it, or not. The user put it on hold | When setting up a tool |
| 2026-12-30 | A hook that notices a missing line in the [history](history.md) log at the end of a reply | Add it, for the chief only (recommended), or not | When setting up a tool |
| 2026-12-30 | Where to back up `~/chief` | A private repository, for the user's own machines only (recommended), an external disk, or none | When setting up a tool |
| 2026-12-30 | Permission to connect to a machine used for tests | For each job, as [guards](guards.md) section 2 says now, or once per machine | Before the next test on another machine |
