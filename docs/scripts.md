---
name: scripts
description: How to write, test and first run a script that changes existing files, settings or remote state, and how to run any script. Read it before writing or running one
status: draft
---

# Scripts

[한국어](scripts.ko.md)

This decides how to handle a script that can do damage, so that a mistake can be seen before it happens and undone after it.
What needs permission is in [guards](guards.md).

It covers a script that deletes, overwrites or moves what was there before the run, changes settings or links, or changes
state on another machine or service. For any other script only section 4 holds. The same goes for a script that changes
nothing but committed files in the job's own working copy, because git is the way back there.

## 1. Before writing

- Know the way back first: a backup, or a commit to return to. If there is none, tell the user before the first real run.
- Take the target path as an argument instead of fixing it in the script.
- Read settings from a file or the environment. Never write a secret into the script.

## 2. Writing

- Stop at the first error, and quote every path and variable.
- Offer `--dry-run`, which shows what would change and changes nothing. Where it fits, offer `--check`, which only looks at
  the present state.
- Before deleting or overwriting, check the path: it is absolute, it is not the root or a home folder, it lies inside the
  expected folder, and it is not an unexpected link. Print what will go.
- Move what is deleted to a trash folder, as [guards](guards.md) says, except temporary files the script made itself.
- When cleaning up, remove only what this run created. If something the script is about to create already exists, refuse.
- Refuse instead of guessing when an item is unknown, a name clashes or a list is missing.
- Stop a process by its id, after checking that it is the right one. Never by a name pattern.
- Write the commands as plain lines. Do not put them together at run time, because then neither a person nor a check can read
  what will run.

## 3. The order of testing

1. The static checks for the language.
2. The automated tests. A fixed bug gets a test that shows it.
3. `--dry-run` on the real input. Read the output before going on.
4. A real run on a test path, then `--check`.
5. The real target, then `--check` again.

- Until the user approves step 5, do not touch the real home folder, the real tool settings or the only copy of anything.
- A test that lets a script stop processes, or reach other machines or services, runs against stand-ins, never against the
  real ones.

## 4. Running

- Read a script that someone else wrote, and what it calls, before running it.
- Do not edit a shell script while it runs. The shell reads it as it goes and can run a mix of old and new. Stop the run
  first, or write a new file.
- A script that is hard to undo is high risk: section 4 of [verification](verification.md) says what that adds, and
  [review](review.md) how to review it. That review comes before the first real run.
- Keep the command, the target, the result and the place of the log.

## Limits

- A dry run shows only what the script knows. The real run can still fail on something that changed in between.
