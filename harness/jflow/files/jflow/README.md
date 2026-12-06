# jflow: the session structure

The front document of jflow: what it is, how it runs, its files, on/off, and checks. The life
of one plan is in `docs/overview.md`. When this page and the code differ, the code is right.

## 1. What it is

- Role sessions (plan, impl, review, eval, probe, web) are Claude Code sessions a cron
  delivery script starts in the background, one work folder per task.
- They never talk to each other. The only shared state is an append-only ledger, written
  through `jflow` and the same library in the hooks and the delivery script.
- chief is a long-lived session the user starts. The user answers (PR GO and the like) on
  the board file; chief records the answers with `jflow answer`.
- Chief mailbox: every line meant for chief (an escalate, a question to chief, a close-note,
  the `jflow done` of a probe, eval or web task) is an unread chief item until chief runs
  `jflow handled <id>`. The items are computed from the ledger, so nothing files them and a
  new chief session sees the same ones. Chief keeps one `jflow await` running as a background
  command; it exits with the unread items, and that exit re-invokes chief.
- Review results and PR GO are pinned to a target (document fingerprint, or repo, base and
  head). Each GPT review is one `codex exec` process; each Claude review is one session.

## 2. How it runs

| # | Step | Where |
|---|---|---|
| 1 | cron runs `deliver.py tick` every minute. | crontab line `# jflow-deliver` |
| 2 | The tick folds the ledger, reads the session list, and applies the first matching `flow.json` rule per event (none: escalate to chief). | `jflow/bin/deliver.py`, `jflow/flow.json` |
| 3 | `launch`: writes `TASK.md` in `<work_root>/<role>/<plan>/` (review: `<work_root>/review/<plan>-<suffix>/` with `in/REQUEST.md`), then `claude --bg --agent jflow-<role> -n <role>-<plan>` there. | `deliver.py:1506-1649` |
| 4 | The SessionStart hook attaches the session to its launch line and writes the marker `run/sessions/<sid>.json`. No marker: the jflow hooks do nothing. | `hooks/jflow_session.py` |
| 5 | The session works and reports only through `jflow` (`inbox`, `checkpoint`, `request review`, `wait`, `effect`, `pr-open`, `result`). | `jflow/bin/jflow`, `jflow/lib/jflowledger.py` |
| 6 | `jflow_guard` limits writes to the work folder and the role's `write` paths; `git push` / `gh pr create` only inside an open effect (PR: valid PR GO at that head). | `hooks/jflow_guard.py` |
| 7 | `jflow_stop` blocks a stop while events wait or work is not checkpointed; `jflow_stopfail` records a failure or usage-limit stop. For chief only: SessionStart prints the unread mailbox count and the `jflow await` command, `jflow_stop` blocks once while items are unread or no await is armed, and `jflow_prompt` adds the unread items to each user prompt. | `hooks/jflow_session.py`, `hooks/jflow_stop.py`, `hooks/jflow_stopfail.py`, `hooks/jflow_prompt.py` |
| 8 | Later ticks wake sessions (`claude --bg --resume`), nudge idle ones, resume after a limit reset, write `run/deliver.heartbeat`. | `deliver.py` |

A review, from request to PR:

| # | Step |
|---|---|
| 1 | The author runs `jflow checkpoint`, then `jflow request review`. |
| 2 | The tick makes a review task per reviewer the rule names (normal risk: GPT; high: GPT and Claude). |
| 3 | GPT: while a `slots.gpt` slot is free, the tick writes `packets/<task>/<n>/body.md`, commits `gpt-run` and starts one detached `codex exec` (the review's model id and effort) under `bin/gpt_run.py` in `~/worker/gpt-rv/runs/<id>/`. When the run has ended, a later tick reads `rc` and the three header lines of `runs/<id>/review.md`, copies it to `reports/<date>-<id>.md` and writes `result`. Any other end (exit status, usage limit, timeout `timeouts.gpt_review`, lost process, no or bad file) is a failed GPT review: normal risk gets a Claude review (`cross: false`), high risk escalates. |
| 3' | Claude: a `jflow-review` session reads `in/`, writes `out/review.md`, runs `jflow result`. Once the result line is in the ledger, the tick stops that session (`stop`, reason `review-done`). |
| 4 | Pass check (`jflowledger.can_pass`): last request, same target, no fix, `open_high` 0, every needed reviewer. Fix: the author is woken. |
| 5 | Plan passed: the impl task is registered and launched. Impl passed: a PR GO question for the reviewed head. |
| 6 | The user writes `<qid>=go` on the board; chief runs `jflow answer`; impl is woken, checks HEAD, `jflow effect begin --what pr-create`, opens the PR, `jflow pr-open`. |
| 7 | PR events and the merge come in as chief's `jflow event add`; chief closes the plan. |

## 3. File map

Source paths under `jun-harness/claude/` are written from there, others from the repo root.
`update.sh` builds `dist/`; `link.sh` links `~/.claude/<entry>` to `dist/.claude/<entry>`.

| Source | Deployed | What it does | Run by, when | Reads / writes |
|---|---|---|---|---|
| `jflow/bin/jflow` | `~/.claude/jflow/bin/jflow` (`~/.local/bin/jflow`: hand-made link) | The ledger CLI; `jflow await` is chief's blocking wait. | Sessions, chief, the user | Reads config, ledger, board, `repo/`, `run/deliver.heartbeat`, `run/hook-errors.log`; writes ledger, markers, `run/chief-await*` |
| `jflow/bin/deliver.py` | `~/.claude/jflow/bin/deliver.py` | One tick (section 2). | cron, every minute | Reads config, ledger, `flow.json`, sessions, `/proc` (GPT runs), `run/limits.json`; writes ledger, `TASK.md`, `in/`, `packets/`, `run/deliver*`, `run/gpt-run/*`; starts GPT runs |
| `jflow/bin/status.py` | `~/.claude/jflow/bin/status.py` | Status board, read only. | `jflow status` | Reads ledger, `run/*`, session list, `/proc` (GPT runs) |
| `jflow/lib/jflowledger.py` | `~/.claude/jflow/lib/jflowledger.py` | Config, identity, `commit` (the one writer), fold, transitions, `can_pass`. | All of the above, the hooks | `ledger.jsonl` under `ledger.lock` |
| `jflow/flow.json` | `~/.claude/jflow/flow.json` | The rule table of the delivery script. | `deliver.py`, `jflow flow` | - |
| `jflow/config.json` | `~/.config/jflow/config.json` (link) | Paths, slots, models, write paths; the switch. | Everything (`$JFLOW_CONFIG` in tests) | - |
| `jflow/bin/gpt_run.py` | `~/.claude/jflow/bin/gpt_run.py` | The wrapper of one GPT run: waits for the start grant, becomes a subreaper, runs `codex exec`, writes `rc`, outlives every descendant. | `deliver.py` | `run/gpt-run/<id>/{out,rc}` |
| `jflow/templates/gpt-reviewer.md` | `~/.claude/jflow/templates/gpt-reviewer.md` | The GPT reviewer's instructions; each body file names it. | Codex, per review | - |
| `jflow/templates/TASK.md`, `STATE.md`, `report.md`, `review-result.md`, `role-card.md` | `~/.claude/jflow/templates/` | Shapes only; no code reads them. | People | - |
| `jflow/docs/*.md` | `~/.claude/jflow/docs/` | Reference (section 6). | chief at start, sessions | - |
| `hooks/jflow_session.py` | `~/.claude/hooks/` | SessionStart: attach, marker, chief/idea self-register; chief: the unread mailbox count and the await command. | Every session start | Ledger, `run/sessions/`, `run/pending/` |
| `hooks/jflow_guard.py` | `~/.claude/hooks/` | PreToolUse: write limits, push/PR gate. | Every Edit/Write/Bash call | Marker, config, ledger (read) |
| `hooks/jflow_stop.py` | `~/.claude/hooks/` | Stop: block while events wait or work is not checkpointed; chief: once while mailbox items are unread or no await is armed. | Every stop | Ledger (read), marker counters, `run/chief-await*` (read) |
| `hooks/jflow_prompt.py` | `~/.claude/hooks/` | UserPromptSubmit, chief only: adds the unread mailbox items (and a missing await) to the prompt context. | Every user prompt | Ledger (read), `run/chief-await*` (read) |
| `hooks/jflow_stopfail.py` | `~/.claude/hooks/` | StopFailure: `stop` line, stopped-limit. | Every failed stop | Ledger, `run/stopfail-raw.jsonl`, `run/limit-stop.json` |
| `hooks/jflow_hooklib.py` | `~/.claude/hooks/` | Shared gate (no config / no marker: exit at once), fail open. | The five hooks | `run/hook-errors.log` |
| `settings.json` (hooks section) | `~/.claude/settings.json` | Registers the five hooks. | Claude Code | - |
| The overlay layer's `claude/settings.json` | `~/.claude/settings.json` (merged) | Denies `Edit` of the ledger file. | Claude Code | - |
| `statusline-command.sh` | `~/.claude/statusline-command.sh` | Writes the limits file for marked sessions (at most once a minute). | Every status line refresh | `run/limits.json` |
| `agents/jflow-*.md` (8) | `~/.claude/agents/jflow-*.md` (links) | Role cards. | `claude --agent jflow-<role>` | - |
| `link.sh` (`--jflow-*`) | - | Makes the config link and the GPT review folders; removes the old GPT window links. | The user, after `update.sh` | Links only |
| `tools/jflow_rollback.sh` | - | Turns the structure off (section 4). | The user | crontab, config link |
| `Makefile` | - | `make check`: shellcheck and tests. | The user | - |
| `tests/test_jflow_*.py`, `tests/jflowfx.py`, `tests/jflow_shims/` (fake `claude`, `codex`) | - | Tests (section 5). | pytest | `tmp_path` only |

Runtime places (not in git):

| Place | What |
|---|---|
| `~/chief/jflow` (`<data_root>`) | `ledger.jsonl`, `ledger.lock`, `packets/` (GPT body files), `run/` |
| `~/chief/jflow/run` | `sessions/<sid>.json` (markers), `pending/`, `deliver.heartbeat`, `deliver.lock`, `deliver-state.json`, `limits.json`, `limit-stop.json`, `gpt-run/<id>/{rc,out,killed,alone,started,ended}` (GPT runs), `hook-errors.log`, `stopfail-raw.jsonl`, `chief-await.json` (pid and session id of chief's running await; removed when it ends), `chief-await.lock` (held while it runs: a record without the lock is not a live await), `chief-await.handoff.lock` (held while an await starts), `chief-await-seen.json` (the size and inode of `hook-errors.log` already reported to chief); `limit-stop.json`, `hook-errors.log`, `stopfail-raw.jsonl` and the `chief-await*` files appear only once needed |
| `~/worker` (`<work_root>`) | Task folders `<role>/<plan>/`, and `review/<plan>-<suffix>/` once a Claude review runs |
| `~/worker/gpt-rv` | `runs/<id>/` (one folder per GPT run, with its `review.md`), `reports/` (the copies the `result` lines name); window-era `queue.md` and `queue-archive/` are left as they are |
| `~/chief/board.jsonl` (`board_path`) | JSON lines (`id`, `ws`, `title`, `body`); `jflow answer` takes only the user's lines (`bin/jflow:72-94`). No tool here writes it; absent until the first line. |
| crontab | `* * * * * HOME=~ PATH=... python3 ~/.claude/jflow/bin/deliver.py tick >>~/.cache/jflow-deliver.cron.out 2>&1  # jflow-deliver`, installed by hand (`crontab -l` has the full line) |
| `~/.cache/jflow-deliver.cron.out` | The tick's stdout and stderr |

## 4. On and off

On needs all of:
- the config link: `./link.sh --jflow-config ~/.config/jflow/config.json` (or the `<home>`
  shorthand), with `"enabled": true`;
- the GPT side: `./link.sh --jflow-gpt-rv ~/worker/gpt-rv` (the `runs/` and `reports/`
  folders), and `codex_bin` (`~/.local/bin/codex`) must run, logged in, from the cron line's
  environment; there is no window to open;
- the crontab line above.

Off: `tools/jflow_rollback.sh --dry-run`, then `--apply --allow-real-home`. It drops the
`# jflow-deliver` crontab line and moves the config to `config.json.off`; with `--links` it
also puts back `~/.claude/agents.pre-stage1`. `--check` says whether it is all off. Nothing is
deleted and running sessions are left alone.

What "off" means: with no config (or `enabled` not true) the tick exits 0 and writes nothing,
the hooks exit at once, the status line writes no limits file, and `jflow` says "no config"
(exit 2). `link.sh` does not link the config again while `config.json.off*` exists; to turn
on again, move the `.off` file back (or away and relink) and restore the crontab line.

## 5. Checks

- `jflow check`: every ledger line valid and every transition allowed (exit 3 with line numbers).
- `jflow status`: heartbeat age (`DELIVER STALE` after 5 min), hook errors, the chief mailbox
  (unread items, whether an await is armed), limits, plans and
  tasks, sessions, the GPT reviews that run or wait, open questions and escalations.
- `./update.sh --dry-run`: dist/ untouched, forbidden words, merge, G1 check, into a temporary
  folder (no tests; `dist/` and git unchanged).
- `make check`, or `.venv/bin/python -m pytest -q -p no:cacheprovider tests`:

| Test | Covers |
|---|---|
| `test_jflow_ledger.py` | Transitions, `commit` (keys, crash, concurrency), broken lines, overlap, `can_pass`. |
| `test_jflow_cli.py` | Identity, board answers, effects, PR GO at a head, checkpoints, inbox. |
| `test_jflow_flow.py` | `flow.json` shape, lookups, unknown events. |
| `test_jflow_deliver.py` | The tick end to end with fakes (`jflow_shims/`): launches, wakes, GPT runs (fake `codex`), review session stops, crashes, off. |
| `test_jflow_cancel_race.py` | A task cancelled or closed around its launch. |
| `test_jflow_gpt_run.py` | The GPT run wrapper and the process rules (grant, subreaper, kill). |
| `test_jflow_hooks.py` | The five hooks run as processes, and their settings entries. |
| `test_jflow_mailbox.py` | The chief mailbox (each source, handled, a new chief session) and `jflow await` (items, stale heartbeat, hook errors, record, replacement). |
| `test_jflow_rework.py` | The fixes after the first GPT review of the structure. |
| `test_jflow_status.py` | The status board, heartbeat, `--json`, read only. |
| `test_jflow_statusline.py` | The limits file; status line output unchanged. |
| `test_jflow_rollback.py` | `jflow_rollback.sh` on a throwaway home and crontab file. |
| `test_jflow_agents.py` | The eight role cards. |
| `test_jflow_review_severity.py` | The review verdict decided by finding severity. |
| `test_link.py` | `link.sh`, including `--jflow-config`, the GPT folders and old GPT links. |

## 6. Where to read next

- `docs/overview.md`: who does what, one plan's life, when the path breaks.
- `docs/structure.md`: the parts and the switch.
- `docs/ledger.md`: line kinds, states, the pass rule.
- `docs/tools.md`: every `jflow` command and exit code.
- `docs/gpt-review.md`: one `codex exec` per GPT review.
- `docs/review-rules.md`: who reviews what, with which model.
- `docs/checkpoint.md`: checkpoints, resumed attempts, external effects.
- `docs/md-format.md`: STATE, report and review result formats.
