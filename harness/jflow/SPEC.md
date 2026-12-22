# jflow contract

jflow runs a job (a code change or a piece of research) through fixed steps, each done by a
separate agent session, and keeps every result as a line in one ledger. This file is the
contract those sessions share. It names no company and no agent tool: any tool that can run a
shell command, read files and follow a card can take any role. What differs from tool to tool
is kept in one engine file per tool (`engines/<tool>.json`) and in where the hooks are attached.

Read it with the card of your role (`harness/agents/jflow-<role>.md`) and the flow card of the
job (`flows/<flow>.md`). When they disagree, the card of your role wins for how you work, and
this file wins for what you may write.

## Parts

| part | what | where |
|---|---|---|
| contract | roles, steps, the ledger kinds, the commands below | this file, `ledger-kinds.json`, the role cards, the flow cards |
| common base | the only code: checks, ledger writes, sessions | `jflow.py` and `jflow_*.py` beside it |
| engines | how one agent tool runs one turn of a session | `engines/<tool>.json` |
| guards | what is never run, and the scripts that check it | `harness/hooks/` |
| attachment | where a tool calls the guards | the tool's own settings (see Guards) |

A new agent tool needs an engine file and the guards attached. Nothing in the common base,
the cards or this file changes for it.

## Roles

| role | who starts it | reads | writes | never |
|---|---|---|---|---|
| chief | the user, in the jflow home folder | the ledger, policy, `out/` | ledger lines of its kinds, `spec.md`, `out/returned.md` | edits `repo/`, pushes, merges, opens or comments on a PR, runs an agent tool's own command |
| plan | chief, through `jflow session` | spec, flow card, `repo/` | `out/plan.md`, its ledger lines | edits `repo/` |
| test | chief, beside work | `out/plan.md` (`## Common`, `## Test`) | the test files in `repo/`, `jflow submit --step test` | writes code that is not a test |
| work | chief, beside test | `out/plan.md`, the recorded tests | one commit in `repo/`, `jflow submit`, the exit (push, pull request, export) | edits a recorded test file, merges |
| review | chief, a new session per round | what it reviews, the flow card | `out/review-<plan\|work>-<round>.md`, `review.done` | edits `repo/`, commits, checks out |

Only chief starts sessions, and only through `jflow session`. A role session never starts an
agent tool (`claude`, `codex` or another) and never writes to another session.

## Steps

`plan` → `plan-review` → (`test` and `work` at once) → `work-review` → exit. A job may skip
`plan` (then it starts at `work`) or `test`. The chief card says how each step ends, what
happens on `changes`, and the limits.

Limits (numbers in `policy.json`): `max_review_rounds` rounds per review step; 3 failed work
submits in a row and `jflow submit` refuses (`submit.blocked`); then the job goes back to the
plan once; `max_restarts` restarts of a step; `stall_minutes` without a change is a stalled
session. Past a limit the job stops; it never goes on by itself.

## Ledger

`<home>/ledger.jsonl`, one JSON object per line, only appended. Every line has `t` (UTC),
`by` (a role or `user`), `job` and `kind`. `ledger-kinds.json` lists every kind: who may write
it (`by`), the fields it must have, their types and the values they may take, and `say: false`
for the kinds only the script writes (`verified`, `submit.failed`, `submit.blocked`,
`tests.locked`, `exported`).

Write a line only with

```
python3 <jflow.py> say [--by ROLE] [--ledger FILE --job JOB] KIND key=value key:=json ...
```

- `key=value` is text; `key:=` is JSON (`round:=1`, `exit:='["pr"]'`, `done:=true`).
- The writer is `$JFLOW_ROLE` (set by `jflow session`); `--by` must agree with it.
- Without `--ledger` and `--job`, the job is found from the current folder (`repo/` or the job
  folder hold its marker).
- It refuses a line that breaks the table (exit 2, the reason on stderr), and a work review that
  left `repo/` changed or does not name the commit it reviewed. A short commit that HEAD starts
  with is written as the full sha.

`python3 <jflow.py> check --ledger FILE` checks a whole ledger: `N lines, no problem`, or
`line N: ...` for each bad line and exit 1.

## Sessions

Chief runs every role session with `python3 <jflow.py> session ...` (the chief card shows each
command). One process runs one turn; the next turn is a wake.

| command | what |
|---|---|
| `start --role R --step S --round N --message T [--restart]` | the session `S-rN`, in the background, in the job folder. `--restart`: its first message says a session before it stopped there. Exit 3: one of that name runs. Exit 5: the engine has no free slot (`max_live`). |
| `wait --name X --timeout SEC` | until it ends: `rc`, `session_id`, and for a read-only review `collected`. Exit 124 at the timeout, with `idle_minutes`. |
| `wake --name X --message T --reason W` | the next turn: the same conversation when the engine can resume, else a new session told to go on from the ledger, `out/` and `repo/`. Exit 3 while it runs. |
| `stop --name X` | stops its process group, after checking the process is this session's |
| `list`, `last --name X` | the sessions and their state; the end of the last log |

`start` and `wake` take `--dry-run`: print the command, start nothing. Starts, wakes and the
collecting of an answer take a lock in the chief home, so two never race for a name or a slot.

A session gets `JFLOW_ROLE`, `JFLOW_JOB`, `JFLOW_LEDGER` and `JFLOW` (the path of `jflow.py`) in
its environment. Its first message, written by jflow, names its card, this file, the job
folder, the ledger and the `say` command; chief adds the flow card, the type, the step, the
round, the files to read and the nodes. Files: `<job folder>/out/sessions/`.

### A read-only review

When the engine has `readonly_start`, a review runs in the tool's read-only mode: it can write
no file and no ledger line. It gives its whole review as the final answer, and the last
non-empty line of that answer is

```
jflow-review: {"verdict": "approve|changes", "high": <number>, "commit": "<sha>", "targets": ["work", "test"]}
```

(`commit` and `targets` only for a work review). `jflow session wait` writes the answer above
that line to `out/review-<plan|work>-<round>.md` (when that file is there from an earlier count of
the rounds, to `out/review-<plan|work>-<round>-<session>-<turn>.md`) and says `review.done` for
it (`via: jflow`).
A wake of a read-only review uses `readonly_resume` when the engine has it, else a fresh
read-only start; it never runs the writable `resume`.

## Engines

`engines/<tool>.json`, found in `<home>/engines/` first, then beside `jflow.py`. The job's engine
is `engine` of its `job.added` line, else `engine` of the policy, else `claude`. A session keeps
the engine it was started with.

| key | what |
|---|---|
| `start` | the command of a first turn (required) |
| `resume` | the command of a next turn in the same conversation; without it a wake starts afresh |
| `readonly_start`, `readonly_resume` | the same for a review that runs read-only; without `readonly_start` the review writes its own file and line |
| `session_id` | a regular expression whose first group finds the conversation id in the log |
| `env_drop` | environment variables the tool must not inherit (a tool's markers of running inside itself) |
| `roles` | per role: `model`, `effort` (absent: the tool's default) |
| `max_live` | how many sessions of this engine run at once |
| `about` | one paragraph for people |

A command is a list of words. `{message}`, `{model}`, `{effort}`, `{job_folder}`, `{home}`,
`{answer_file}` and `{session_id}` are filled in. A list inside the list is a group that is left
out when one of its placeholders is empty (`["--model", "{model}"]`). The current folder is
the job folder; stdin is empty; stdout and stderr go to the log.

### Starting chief

Chief is an ordinary interactive session of any tool, in the jflow home folder (it holds the
ledger). With Claude Code: `claude --agent jflow-chief`. In a tool without named agents: start
it there and ask it to read `harness/agents/jflow-chief.md` and act as chief. Chief needs a shell,
and to be let run `python3 <jflow.py> ...` without a dialog. Role sessions are its child
processes and get its limits: run chief outside the tool's sandbox, with network, or no session
can write `work_root` or push. jflow drops the `env_drop` variables of every engine file from a
session's environment, so a tool does not think it runs inside chief's tool. The tool of chief and the engine of
the role sessions need not be the same.

### Adding a tool

1. Write `engines/<tool>.json`. The tool must run one turn without a person: no question, no
   permission dialog (run it in a mode that allows editing files and running commands in the
   job folder, and network for push and pull requests).
2. Check its commands: `jflow session start ... --dry-run` and `wake ... --dry-run` print them.
3. Attach the guards (below).
4. Check the exits the tool must reach: a sandbox that may write only the job folder cannot
   write an `export` destination or a vault copy (`file`, `vault` exits).
5. Run a practice job (a scratch repository, exit `none`) through every step; it passes when
   `jflow check` finds no problem and `jflow status` shows the job done. Write in `to-check.md`
   what you could not run.

## Guards

`harness/hooks/` holds the rules and the scripts that check them; where they are called from
depends on the tool.

| guard | what it skips |
|---|---|
| `guard_rm.py` | deletes outside the project and temporary folders, and protected paths |
| `guard_git_push.py` | pushes to others' repositories, forced pushes to main, branch deletes, GitHub changes other than opening a pull request; in a jflow working copy, a push or pull request whose commit lacks its receipts (`jflow check-exit`) |
| `report_skipped.py` | shows the user what was skipped |

A guard reads a command without running it and answers by exit status: 0 run it, 2 skip it
(the reason on stderr). Two entries:

- the hook JSON of the tool on stdin (`tool_name`, `tool_input.command`, `cwd`), as Claude Code
  and Codex send it to a hook that runs before a shell command;
- `guard_X.py --command "<shell command>" [--cwd DIR]`, for any other tool.

Attach them where the tool checks a shell command before it runs. A tool with no such place:
put small wrappers named `git`, `gh` and `rm` first in the session's `PATH` that call the guard
with `--command` and run the real program only on exit 0. A skip never asks the user; it is
recorded in `~/.local/state/harness/skipped/`.

## What is checked by code, and what by the chief

The script checks the gates: the line table, the submit gate (tests unchanged, one commit,
the verify command passes), the exit receipts, a review that left `repo/` as it was. The chief
decides the steps, from the ledger, following its card. Code that decides steps belongs in no
script.
