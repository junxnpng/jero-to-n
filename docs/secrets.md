---
name: secrets
description: How to use a password, key or token without seeing its value. Read it before running a command that needs one, such as a login or a call to a service
status: draft
covers:
  - scripts/with-secret.sh
---

# Passwords, keys and tokens

[한국어](secrets.ko.md)

One principle: **you know the name and how to pass it, never the value.** [guards](guards.md) section 1 says what is
forbidden; this says how the work still gets done.

## 1. Order

1. Find the line for the task in `~/chief/secrets.md`.
2. If the tool is already logged in by itself, just run it. No name is needed.
3. Otherwise check that the name has a value: `scripts/with-secret.sh --check HF_TOKEN`. It says only `set` or `not set`.
4. Run the command with that name alone: `scripts/with-secret.sh HF_TOKEN -- hf download MODEL`. The script gives the command
   only the names listed, and shows `***` where a value would appear in the output.
5. If there is no line, or no value, skip that part as [guards](guards.md) section 3 says, and tell the user which name is
   needed and what for. The user puts the value into the file as a line `export NAME='value'`; never ask for it in the
   conversation. Then the agent that talks to the user adds the line to the table.

`scripts/` is next to the [AGENTS.md](../AGENTS.md) that was loaded. From another folder, use its full path. The file with the
values is the user's; do not open it. `scripts/with-secret.sh --help` says where it is.

## 2. The table of names

`~/chief/secrets.md` is not in a repository, because names alone can show which services someone uses. It holds no values.

| Column | What to write |
|---|---|
| Task | What it is used for |
| Name | The names of the variables, or "logged in" when the tool keeps the login itself |
| How to pass it | The way from section 3 |
| Limits | What it must not be used for |

- Use only names that are in the table, only for the task in that line, and send them only to the service they belong to.
- A line is no permission. Whatever others will see, costs money or changes another machine still needs what
  [guards](guards.md) section 2 says.

## 3. How to pass it

A name in a command turns into the real value when the command runs. As an argument, others on the machine can see it in the
list of processes. Take the first way that the program supports:

| Way | Example |
|---|---|
| The tool's own login | `gh`, `ssh` with an agent |
| The program reads the variable itself | `with-secret.sh HF_TOKEN -- hf download MODEL` |
| Standard input | `with-secret.sh API_TOKEN -- bash -c 'printf "header = \"Authorization: Bearer %s\"\n" "$API_TOKEN" \| curl -sS --config - https://api.example.com/items'` |

Put the part with `$NAME` in single quotes, as above. In double quotes, your own shell fills it in too early, and it is empty
there.

## 4. Never

- Pass a value as an argument, such as `-p "$PASSWORD"` or `-H "... $API_TOKEN"`.
- Make it visible: `echo`, listing the variables, `set -x`, `curl -v`, printing a part of it, or encoding it first.
- Write it anywhere: files, commits, the log, `run.md`, `env.txt`, instructions to another agent. Write the name only.

## 5. When a value was seen

Also when the user put it into the conversation themselves. Do not repeat it, do not use it, and tell the user the name, where
it can be seen, and that it has to be replaced. The conversation is kept, so deleting a line does not help.

## Limits

- An agent that may use a value can also get at it. The script prevents accidents, not intent. Reading the file and listing
  the variables have to be blocked by the tool as well ([guards](guards.md) section 4).
- The script hides a value only as it is: not when it was encoded, cut or printed over two lines, and not all of two values
  that overlap. A very short value also hides ordinary text that happens to match.
- While the command runs, the values are in its environment, and other programs of the same user can read them there.
- Tokens that can do little and end soon do the least harm. Choosing them is up to the user.
