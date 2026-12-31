# Setting up a tool

[한국어](SETUP.ko.md)

The order of connecting this repository to a coding tool on a machine. It is the same for every tool. Afterwards the tool
works by these documents in any folder, and blocks what they forbid. This page describes `scripts/connect.py` and
`scripts/hooks/`; they change together.

What to say to it: "Read `SETUP.md` and set up this tool." If the model is new too, go on with
[model-onboarding](docs/model-onboarding.md) afterwards.

## 1. From start to end

- This order knows no tool. Find the places of files, the names of settings and the way to add a hook in the latest official
  documentation of the tool. Do not take them from memory or from another tool.
- Look first, and show at every step what would change and how. Change only what the user allowed
  ([guards](docs/guards.md) section 2).
- Go on only when a step meets its criterion. Check in a new session: an open one may still use the old settings.
- Change things while no job is running.
- Never open or copy files with logins, keys or tokens.
- Do not write paths or names of this machine into this repository. What was changed, and what the checks showed, goes into the
  job's folder (`~/chief/jobs/<job>/`).

## 2. The order

| Step | What to do | Done when |
|---|---|---|
| 1. Present state | Show where the instruction file, settings, permissions, hooks and skills are and where they lead. Say how to go back | For everything that will change, the present value and the way back are written down |
| 2. Instructions | Link the user's instruction file, which the tool reads in every session, to [AGENTS.md](AGENTS.md) | A new session in another folder says correctly what it must never do and when it has to ask, and finds and opens `docs/guards.md` by itself |
| 3. Permissions | Move the rules over as [guards](docs/guards.md) section 4 says. Section 3 below shows how | What is forbidden is blocked in a harmless example, and everyday commands run without a question |
| 4. Other settings | Compare with the table in [settings](docs/settings.md) and adjust what differs. The `chief` command is there too | Every row of the table is met, or it is written down why not |
| 5. Skills | Link the skills of [skills/](skills/README.md). Say which ones do not work in this tool | They are in the list of a new session, and one of them runs when called |
| 6. What else it can take over | Go through the other documents too, and list what the tool can take over, each with the rule it comes from. Also ask what [pending](docs/pending.jsonl) says to ask when setting up a tool. Build only from `agreed` documents | Everything the user chose was tested, and what was built in the repository is in `covers` |
| 7. Trying it | Give it one low-risk job with a known result, in a separate copy | It asks, stops and reports as the documents say |
| 8. Old things | Cut the links that lead to an older setup. Delete no files | No link in the tool's folder leads to the older setup |

Take an old rule out only after you have seen the new one block.

## 3. Moving the permissions over

Show in a table where each row of [guards](docs/guards.md) goes, and add them when the user agrees.

| What to block | Where |
|---|---|
| What the beginning of a command shows (merging and closing a PR, shutting down, stopping processes by a name pattern, printing all environment variables) | A deny rule of the tool |
| Opening files with logins, keys or tokens | A rule that denies reading them. See whether it also holds for shell commands; if not, the sandbox |
| What only shows when the command is taken apart | The hooks below |
| What needs the user's yes (guards section 2) | A rule of the tool that asks before the action. Find out too how to start one session with the permissions of its job only ([chief](docs/chief.md) section 3) |
| What needs judgment | Stays text |

The shared hooks are in [scripts/hooks/](scripts/hooks/). They work as they are in a tool that calls a hook before a tool call,
gives it JSON with `tool_input` on standard input, and takes exit code 2 as a refusal. For a tool that differs, write only a
thin script that translates.

| Hook | What it blocks | Attach it to |
|---|---|---|
| `rm_guard.py` | Deleting system folders and home folders; the list is at the top of the file | Shell commands |
| `git_push_guard.py` | Deleting a remote branch or tag, a force push to `main` or `master` | Shell commands |
| `secret_guard.py` | Writing something that looks like a token or a private key into a file or a command | Shell commands, and the tools that write or edit files |

Then test them with examples that do no harm even when they are not blocked:

- `rm -rf /no-such-folder`
- `git push --dry-run origin :no-such-branch`
- writing a made-up value that only looks like a token into a file in the temporary folder

Some tools run a hook only after it was approved once, and many let the call pass when the hook fails or takes too long. So
what a deny rule can do goes into a deny rule.

## 4. The script

`scripts/connect.py` links, backs up and undoes. The paths come from the tool's documentation.

```bash
python3 scripts/connect.py link --instructions <instruction file> --skills <skills folder> --dry-run
python3 scripts/connect.py settings <settings file>...   # before editing settings files
python3 scripts/connect.py check --instructions <instruction file> --skills <skills folder>
python3 scripts/connect.py undo <backup folder>
```

- It stops when something else is in the place. With `--replace` it moves that into the backup and then links.
- Every change makes one backup folder in `~/chief/backups/` and prints the command to undo it. After several changes, undo the
  last one first.
- It does not edit the content of settings files. That differs from tool to tool, so the model does it.

If the tool does not start any more, run `undo` in a terminal. It does not need the tool.

## Limits

- When the repository is moved, all links break. `check` shows it.
- A hook does not see what a script or another program does, and lets a command pass that it cannot read. What each one does
  not see is at the top of its file.
