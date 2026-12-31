---
name: secrets
description: How to use a password, key or token without seeing its value. Read it before running a command that needs one, such as a login or a call to a service
status: agreed
covers:
  - scripts/with-secret.sh
  - docs/tokens-example.env
  - scripts/check-json.sh
---

# Passwords, keys and tokens

[한국어](secrets.ko.md)

One principle: **you know the name and how to pass it, never the value.** [guards](guards.md) section 1 says what is
forbidden; this says how the work still gets done.

## 1. Order

1. Find the line for the task in `~/chief/secrets.jsonl`.
2. If the tool is already logged in by itself, just run it, also when the list has no line. No name is needed.
3. Otherwise check that the name has a value: `scripts/with-secret.sh --check HF_TOKEN`. It says only `set` or `not set`.
4. Run the command with that name alone: `scripts/with-secret.sh HF_TOKEN -- hf download MODEL`. The script gives the command
   only the names listed, and shows `***` where a value would appear in the output.
5. If there is no line, or no value, skip that part as [guards](guards.md) section 3 says, and tell the user which name is
   needed and what for. The user puts the value into the file as a line `export NAME='value'`; never ask for it in the
   conversation. Then the agent that talks to the user adds the line to the list.

`scripts/` is next to the [AGENTS.md](../AGENTS.md) that was loaded. From another folder, use its full path.

The values are in `~/.config/my-secrets/tokens.env`, the same path on every machine. The file is the user's: only they can
read it (`chmod 600`), and you do not open it. It never goes into `~/chief`, which agents search and which may be backed up,
nor into a repository. On a new machine the user makes it from [tokens-example.env](tokens-example.env), which has the names
without values.

## 2. The list of names

`~/chief/secrets.jsonl` is not in a repository, because names alone can show which services someone uses. It holds no values.
Each line is one task:

```json
{"task": "Download models and data from Hugging Face", "names": ["HF_TOKEN"], "how": "the program reads it", "limits": "read only"}
```

| Field | What to write |
|---|---|
| `task` | What it is used for |
| `names` | The names of the variables. Empty when the tool keeps the login itself |
| `how` | The way from section 3, or `logged in` when the tool keeps the login itself |
| `limits` | What it must not be used for |

- Use only names that are in the list, only for the task in that line, and send them only to the service they belong to.
- A line with an empty `task` is a name whose use is not settled yet: do not use it.
- A line is no permission. Whatever others will see, costs money or changes another machine still needs what
  [guards](guards.md) section 2 says.

### Names that can be in it

The common ones, the same as in [tokens-example.env](tokens-example.env); change both together. Which names really exist is
written only in `~/chief/secrets.jsonl`.

| For | Names | How to pass it |
|---|---|---|
| Hugging Face | `HF_TOKEN` | The program reads it |
| GitHub | `GH_TOKEN` | `gh` reads it. Not needed when it is logged in |
| Model APIs | `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` | The official libraries read it |
| Experiment tracking | `WANDB_API_KEY` | The program reads it |
| Cloud | `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN` | The program reads it |
| Database | `PGPASSWORD` | `psql` reads it |
| Publishing packages | `TWINE_USERNAME`, `TWINE_PASSWORD` | `twine` reads it |
| Image registry | `REGISTRY_URL`, `REGISTRY_USERNAME`, `REGISTRY_TOKEN` | The token by standard input: `docker login --password-stdin` |
| Issue tracker | `JIRA_URL`, `JIRA_USERNAME`, `JIRA_API_TOKEN` | Standard input: `curl --config -` |
| Notifications | `SLACK_WEBHOOK_URL` | Standard input: `curl --config -`. The address itself is the secret |
| Server management (IPMI) | `IPMI_HOST`, `IPMI_USERNAME`, `IPMI_PASSWORD` | `ipmitool -E` reads the password |

- When a program reads a name by itself, use exactly that name. Otherwise build it as `<SERVICE>_<KIND>`. The kind is one of
  `URL`, `HOST`, `USERNAME`, `PASSWORD`, `TOKEN`, `API_KEY`, `API_TOKEN` and `WEBHOOK_URL`.
- `URL`, `HOST` and `USERNAME` are no secrets. They are in the file so that everything for one service is together, and they may
  be arguments: `docker login "$REGISTRY_URL" -u "$REGISTRY_USERNAME" --password-stdin`. The rest of section 4 holds for them
  too.
- With several for one service, put what tells them apart in the middle: `IPMI_LAB1_PASSWORD`. When the program reads only a
  fixed name, hand it over inside the command:
  `with-secret.sh IPMI_LAB1_PASSWORD -- bash -c 'IPMI_PASSWORD="$IPMI_LAB1_PASSWORD" ipmitool -E …'`.
- Never in it: private SSH keys, login sessions of a browser or an app, recovery codes. They can do too much and do not expire.

## 3. How to pass it

A name in a command turns into the real value when the command runs. As an argument, others on the machine can see it in the
list of processes. Take the first way that the program supports:

| Way | Example |
|---|---|
| The tool's own login | `gh`, `ssh` with an agent |
| The program reads the variable itself | `with-secret.sh HF_TOKEN -- hf download MODEL` |
| Standard input | The command below |

```bash
with-secret.sh API_TOKEN -- bash -c 'printf "header = \"Authorization: Bearer %s\"\n" "$API_TOKEN" |
  curl -sS --config - https://api.example.com/items'
```

Put the part with `$NAME` in single quotes, as above. In double quotes, your own shell fills it in too early, and it is empty
there.

## 4. Never

- Pass a secret as an argument, such as `-p "$PASSWORD"` or `-H "... $API_TOKEN"`.
- Make it visible: `echo`, listing the variables, `set -x`, `curl -v`, printing a part of it, or encoding it first.
- Write it anywhere: files, commits, the log, `run.json`, `env.txt`, instructions to another agent. Write the name only.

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
