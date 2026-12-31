---
name: scripts
description: How to write, test and first run a script that changes existing files, settings or remote state, how to run any script, and how to give the user a command. Read it before writing, running or giving one
status: agreed
---

# Scripts

[한국어](scripts.ko.md)

How to see a script's mistake before it happens, and undo it after. What needs permission is in [guards](guards.md).

All of this holds for a script that deletes, overwrites or moves what was there before the run, changes settings or symbolic
links, or changes state on another machine or service. For any other, and for one that changes only committed files in the
job's own working copy, only section 4 holds. For one that is given to the user, section 5 always holds too.

## 1. Before writing

- Know the way back first: a backup, or a commit to return to. If there is none, tell the user before the first real run.
- Take the target path as an argument instead of fixing it in the script.
- Read settings from a file or the environment. Never write a secret into the script.

## 2. Writing

- Stop at the first error, and quote every path and variable.
- Offer `--dry-run`, which shows what would change and changes nothing. Where it fits, offer `--check`, which only looks at
  the present state.
- Before deleting or overwriting, check the path: it is absolute, it is not the root or a home folder, it lies inside the
  expected folder, and it is not an unexpected symbolic link. Print what will go.
- Move what is deleted to a trash folder, or check first that a copy exists, as [guards](guards.md) section 2 says. Temporary
  files the script made itself may just go. When cleaning up, remove only what this run created.
- Refuse instead of guessing when an item is unknown, a name clashes, a list is missing, or something the script is about to
  create already exists.
- Stop a process by its id, after checking that it is the right one.
- Write the commands as plain lines, not put together at run time, so that a person and a check can read what will run.

## 3. The order of testing

1. The static checks for the language.
2. The automated tests. A fixed bug gets a test that shows it.
3. `--dry-run` on the real input. Read the output before going on.
4. A real run on a test path, then `--check` if there is one.
5. The real target, then `--check` again.

- When [guards](guards.md) section 2 wants permission for what step 5 does, get it before that step. In steps 1 to 4 do not
  touch the real home folder, the real tool settings or the only copy of anything.
- A test that lets a script stop processes, or reach other machines or services, runs against stand-ins, never against the
  real ones.

## 4. Running

- Read a script that someone else wrote, and what it calls, before running it.
- A command must not wait for an answer that nobody gives, such as a password or a yes. Close its input, use its option for
  running without questions, and set a time limit.
- Do not edit a shell script while it runs: the shell can run a mix of old and new. Stop it first, or write a new file.
- A script that is hard to undo is high risk ([verification](verification.md) section 4). Its [review](review.md) comes before
  the first real run.
- For a script to which sections 1 to 3 apply, write the command, the target, the result and the place of its output into the
  job's file, or into the report when there is none.

## 5. Commands for the user

- Run a command yourself when you can and [guards](guards.md) does not stop you. Do not hand it to the user.
- Every command the user has to run becomes a script file, also a short one. Commands that follow each other go into one file.
- Test it yourself before giving it. Run the static check, and when sections 1 to 3 hold for the script, finish steps 1
  to 4 of section 3. Only the run on the real target is left to the user. If something could not be tested, say what and why.
- The file goes into the job's folder, or into the temporary folder when there is none. It is not committed to a repository.
- The reply says in a sentence or two what it does and what it changes, and gives one line to run, with the full path:
  `bash ~/chief/jobs/<job>/setup.sh`
- Values the user may change are arguments. A secret is used by its name only, as [secrets](secrets.md) says.

## Limits

- A dry run shows only what the script knows. The real run can still fail on something that changed in between.
