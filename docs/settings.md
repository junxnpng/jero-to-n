---
name: settings
description: The settings that should be the same in every coding tool, whatever the vendor. Read it when setting up a tool or a machine
status: agreed
covers:
  - scripts/install-chief.sh
---

# Common settings

[한국어](settings.ko.md)

The values every coding tool should have. This document changes no setting by itself.

## 1. The values

| Setting | Wanted value | Basis |
|---|---|---|
| Automatic compaction | When 40% of the context window is used | Counts what is used, not what is left. If a tool counts from something else, convert it |
| Keeping conversations | 180 days | How long the source in the [history](history.md) log can still be opened |
| Permissions | Writing is free in the job's folder and working copy, the temporary folder, `~/chief/history/` and `~/chief/machines/`. Writing elsewhere goes through the tool's automatic check; a tool without one asks first. Commands run without asking by default; only those that do something in section 2 of [guards](guards.md) ask. Keep the automatic check on where the tool has one. No mode that skips every check | [guards](guards.md) is only text; this is what really stops an agent |
| No waiting for an answer | In a session the user is not watching (background agents, those the chief starts), there is no asking step: an action is allowed or refused, and a refusal goes back to the model at once. What the user allowed for that job is allowed there too ([chief](chief.md) section 3). Tools for asking the user are off there; questions go to the agent that started it. A sign tells the user when a session waits all the same | [guards](guards.md) section 3. A prompt that nobody sees stops the whole job |
| Blocked outright | Everything in section 1 of [guards](guards.md) that the tool can tell | These cannot be undone, or leak at once. How to block them is in section 4 of [guards](guards.md). Only the user changes the list |
| Deleting files | A plain delete command becomes a move to a trash folder | [guards](guards.md) section 2 |
| Agents at the same time | Enough for five jobs with their subagents and reviewers. A tool's limit counts agents, not jobs, so do not set it to 5 | [chief](chief.md) section 3. The chief keeps to the five jobs itself |
| Starting the chief | One shell command, `chief`, that opens a session in `~/chief`, names it `chief`, and adds to the session's own instructions that the user started it as the chief. The agents it starts must not get that instruction; a fork copies it from the chief, so the chief gives jobs to new agents and not to forks. `scripts/install-chief.sh` adds the command for one tool | [chief](chief.md) section 1 |

## 2. Applying them

- When setting up a tool or a machine, compare its settings with this table and show the user what differs.
- Change a settings file only when the user allows it, and make a backup first.
- Look up how the tool writes a value, and in which unit, in its own current documentation.
- If a tool cannot express a value, use the closest one and tell the user.

## Limits

- Nothing checks that a tool still has these values.
