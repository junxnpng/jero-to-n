# The GPT review: one `codex exec` per review

Each GPT review is one detached `codex exec` process. The delivery tick (`bin/deliver.py`)
starts it with the review's model id and effort, in a folder of its own, under a small
wrapper (`bin/gpt_run.py`), and reads its exit status and result file on a later tick.
Nothing is shared between two GPT reviews: there is no window, queue, wake or waiter, and a
plan review (Astra medium) and an impl review (Sol high) run one after the other or at the
same time. Line numbers below are `bin/deliver.py`.

## Parts

| Part | Where |
|---|---|
| Config keys | `codex_bin` (default `codex`; shipped `~/.local/bin/codex`), `gpt_models` (model name -> model id, plain names), `gpt_root` + `gpt_session` (`~/worker/gpt-rv`, now only the folder), `slots.gpt` (default 2), `timeouts.gpt_review` (default 3600 s). Checked by `check_config` (2254-2293). |
| Run folder | `<gpt_root>/<gpt_session>/runs/<queue id>/`: Codex's working folder and the only place its sandbox can write; it writes `review.md` there. |
| Results | `<gpt_root>/<gpt_session>/reports/<date>-<queue id>.md`: the copy the `result` line names. |
| Control files | `<data_root>/run/gpt-run/<queue id>/`: `rc` (exit status), `out` (Codex's stdout and stderr), `killed` (why the tick killed it), `alone` (when a kill first saw the wrapper alone), `started` (pid, start time, time; for people), `ended` (the tick saw the run over). Outside the run folder, so the reviewed process cannot write them. `check_config` refuses a `data_root` inside `<gpt_root>/<gpt_session>`. |
| Body file | `<data_root>/packets/<author task>/<n>/body.md` (`<n>`: the last part of the review task id) (`write_body`, 1488-1520): what to review (document and sha256/16, or repo, base and head with `git diff <base>...<head>`), the author task's goal and done-when from the plan line (`goal_lines`; the done-when numbered, one item per line), the rules file `docs/review-rules.md`, the instructions file, the result file `./review.md`, the three header lines with the target word, the severity line, what to do when the review cannot be done, and the "Previous rounds" section (`rounds_section`): the author's table from the request line with the three instructions, or on a later request without one a line saying so. |
| Instructions | `templates/gpt-reviewer.md`, read from the installed tree (`~/.claude/jflow/templates/`); each body file names it. Nothing depends on Codex loading an `AGENTS.md`. |
| Wrapper | `bin/gpt_run.py` (below). |

`link.sh --jflow-gpt-rv DIR` makes `DIR/runs` and `DIR/reports`. The code never deletes a run
folder or a control folder; they stay as the record of each review (clean by hand when
needed). A window-era `queue.md`, `queue-archive/` and old reports are left as they are.

## The command

An argv list, never shell text built from data, stdin `/dev/null`:
```
<codex_bin> exec -m <gpt_models[model]> -c model_reasoning_effort=<effort>
  -c sandbox_workspace_write.exclude_slash_tmp=true
  -c sandbox_workspace_write.exclude_tmpdir_env_var=true
  -s workspace-write -C <run folder> --skip-git-repo-check
  "Read the file <body> and do exactly what it says; it is the whole request."
```
Never `codex exec resume`: each review is a new Codex session with no memory of an earlier
one. The two `-c` settings take `/tmp` and `$TMPDIR` out of the writable set, so the run folder
is the only place the review can write. Codex can read any file the user can read.

## What a process of a run is

- The wrapper is started with `JFLOW_GPT_RUN=<queue id>` and `JFLOW_GPT_WRAPPER=<queue id>`
  in its environment. The processes of a run are those whose `/proc/<n>/environ` holds the
  `JFLOW_GPT_RUN` entry (compared as a whole entry, never a substring) and every descendant
  of one by the parent chain of `/proc/<n>/stat`, whatever its environment, session or group
  (`proc_table`, `run_procs`, `runs_alive`: 399-415, 418-436, 439-446). A process counts as a
  child only when its start time is not earlier than its parent's.
- A zombie entry is a link in the chain but not a live process. A process whose main thread
  exited while another thread runs reads `Z` in its `stat`; it counts as live when a task of
  it is not a zombie, and its marker is read from a live task (`proc_marks`, 376-396).
- The wrapper is the marked process with both entries whose parent is not in the run
  (`is_wrapper`, 449-450). It takes `JFLOW_GPT_WRAPPER` out of Codex's environment.
- The run is alive while it has a live process. Slots, timeouts, kills, `ended` and
  `jflow status` all use this one test. No stored pid, group or session is used to find or
  signal a process; a signal goes through a pid file descriptor after the start time read by
  the scan is compared again (`signal_proc`, 453-469). A queue id is never used twice, so a
  record kept for ever never points at a stranger.

## The wrapper `bin/gpt_run.py`

`gpt_run.py <grant fd> <out> <rc> <argv>`, standard library only:
1. Reads one byte from the grant fd and closes it. `g` is the start grant; anything else
   (end of file: the tick died or gave up) exits 125 with no `rc` and Codex never started.
2. Sets a SIGTERM handler that does nothing (so a SIGTERM from outside cannot end it before
   its children; the children get the default back at exec) and becomes a child subreaper
   (`prctl(PR_SET_CHILD_SUBREAPER)`). `prctl` failing: `rc` 126, nothing started.
3. Starts Codex with stdout and stderr on `out`; when Codex ends it writes Codex's exit
   status to `rc` (127 when `codex_bin` does not exist, 126 when it cannot be run), through a
   temporary file renamed over `rc`. A failed write leaves no `rc` (the tick reads it as a
   lost process) and never stops the reaping.
4. Reaps children until none is left, then exits. A process of the run whose parent dies
   is handed to the wrapper, so the wrapper is alive, and marked, as long as any descendant
   is, also one that dropped the marker, left the session and lost its parent.

The tick never signals the wrapper while the run has another process: a wrapper killed
first would hand its orphans to init, out of the parent chain. The one exception is a
wrapper that is the run's only process for 2 s at a kill (`<ctl>/alone` keeps when it was
first seen alone, across ticks; stopped, or still waiting for its grant): it cannot exit by
itself, so it gets SIGKILL.

## The two passes of a tick

Pass A, `gpt_reap` (1306-1337), runs right after the ledger fold, before the session list is
read, through `safe` (880). Its runs are the GPT reviews with a `gpt-run` line and no
`ended` file, whatever the task's state (hold, closed plan, cancelled). With none, `/proc` is
not read. Otherwise one scan, then per run:
- not alive: write `ended`;
- alive and its `gpt-run` line is at least `timeouts.gpt_review` old: kill, `timeout after <n> s`;
- alive and its review is closed or cancelled, or its author is cancelled: kill, `cancelled`.

It returns the number of live runs, the base of this tick's slot use. When pass A fails,
every tracked run counts as alive and the slots as full, so nothing starts on an unknown
count. With a broken ledger line the tick does nothing at all, so the deadline and the kills
wait too.

Kill (`run_kill`, 480-534): write `killed` with the reason (unless it is there); its time is
the start of the kill, kept across ticks. Until 5 s after that start, SIGTERM to each process
of the run except the wrapper, scanning again every 0.2 s and signalling what is new; after
it, SIGKILL to what is left, again not the wrapper; one call goes on until 7 s after the start
and at least 2 s of its own. Each call gets half of the time the tick has left, so a kill
that cannot finish leaves time for the other runs and steps, and the next tick goes on from
the kept start (also with a short `timeouts.tick`, it reaches SIGKILL). The wrapper ends by
itself when its last child is gone. A run that still has a process keeps its slot, takes no
outcome, gets a note, and the next tick kills again. A kill takes at most about 10 s per run.

Pass B, `step_gpt` (1339-1367), keeps the repairs (a `gpt-failed` line without its follow-up, a
result line without the close) and skips terminal or inactive reviews and reviews whose
author is cancelled. For every other GPT review, `gpt_one` (1369-1426) takes the first row that
matches. "Alive" is pass A's answer for this tick.

| # | Facts | The tick does | Line |
|---|---|---|---|
| 1 | No `gpt-run` line; no model id for the model, or effort not `^[a-z]+$` | `gpt_failed` `no model id for <name>` or `bad effort`. | 1381 |
| 2 | No `gpt-run` line; slot use >= `slots.gpt` | Note `gpt slots full`; nothing else. Waiting writes nothing. | 1387 |
| 3 | No `gpt-run` line; a slot is free | Start (below); slot use + 1, not given back in this tick. | 1390 |
| 4 | `gpt-run` line; alive | Nothing (it runs, or pass A is still killing it). | 1394 |
| 5 | Not alive; a `killed` file | `gpt_failed` with its reason. | 1397 |
| 6 | Not alive; `rc` an integer other than 0 | `gpt_failed` `limit` when the last 20 lines of `out` (at most its last 4 KB) match `usage limit` or `rate limit`, else `exit <rc>` (127: `codex_bin not found`), with the last 200 characters of that tail. | 1409 |
| 7 | Not alive; rc 0; `runs/<id>/review.md` a regular file (no link, at most 1 MB) whose header parses with the review's target, and not `pass` with `open_high` above 0 | The file is opened once without following a link or blocking (`O_NOFOLLOW`, `O_NONBLOCK`; a named pipe there cannot hold the tick) and its type checked on the open descriptor; the bytes read are parsed and written to the `result` path under a temporary name and renamed over it: the
folder must be a real folder inside the GPT folder, the name itself is never resolved (an
older file or a link there is replaced, never followed), and an error (a folder at the path)
is `gpt_failed` `cannot publish the result`; then the `result` line (`queue_id` set) and the close (`gpt_done`, 1522-1560). | 1426 |
| 8 | As 7 but no such file (also a pipe, device or link), an unreadable header, another target, or `pass` with `open_high` above 0 | `gpt_failed` `no valid result file (<what>)`. | 1424 |
| 9 | Not alive; no `rc`, or an `rc` that is not an integer | `gpt_failed` `process lost (no exit status)`, or `process lost (not started)` without a `started` file. | 1404 |

The exit status is read only when the run is not alive, so a half-written `rc` is never
taken; a valid result file with an exit status other than 0 is row 6. A run whose author is
on hold is killed at its deadline like any other; rows 5-9 are taken when the hold ends.

## Start (row 3)

`gpt_start` (1428-1473), in this order:
1. `write_body`.
2. The folders: `runs/` and `reports/` in `<gpt_root>/<gpt_session>` and
   `<data_root>/run/gpt-run/`, each a real folder inside its root (`shared_dir`, 626-635);
   then the run folder and the control folder of this review (`own_dir`, 605-623): a link or
   anything that is not a folder is the `path-outside-root` escalate; an empty real folder is
   used; one that is not empty is never reused (`gpt_failed` `run folder exists` or `control
   folder exists`). A missing `<gpt_root>/<gpt_session>` or a failed `mkdir`: `gpt_failed`
   `cannot make the run folder: <error>`.
3. Commit `gpt-run` (key `<queue id>:run`; task, queue_id, model, model_id, effort, folder).
   The run is started after this line and never a second time.
4. Under the launch deadline (`launch_deadline`, 538-559; `LAUNCH` 5 s, constants
   316-321): a pipe, then the wrapper, detached, with the read end only (`run_start`,
   562-602; `GPT_PREEXEC` 177 restores the signal mask in the child and makes Python
   fork rather than vfork, so the deadline can interrupt the wait for the exec).
5. The grant: the tick reads the new process's `environ`; with both entries there it writes
   `started` (fsync) and then `g` to the pipe. The write end is always closed in a `finally`,
   so a wrapper without a grant reads end of file and never starts Codex.

What a tick that died leaves:
- after step 2: empty folders and no line: the next tick starts the review as new;
- after step 3, or in steps 4-5 before the grant, or when the launch deadline or the tick's
  55 s cut ends steps 4-5: a `gpt-run` line and no Codex, now or later. Row 9 once no process
  of the run is left; the late wrapper reads end of file and exits;
- after the grant: the run is alive by its marker: counted, killable, and its result read.

A `Popen` that raises `OSError` is `gpt_failed` `cannot start the wrapper: <error>`.

## Failure

Every end without a valid result goes through `gpt_failed` (1562-1603), which first returns
when the run is still alive. Normal risk: a Claude review marked `cross: false` and a
`review-substitute` line. High risk: a `review-absent` line (engine gpt, why = the failure
reason; key `<review task>:absent`), so the request is decided on the Claude result and a
pass asks the user `no-cross`; the `gpt-review-failed` escalate is written only when no
other reviewer is left for the request. With no window, nobody can repair a result file in
place: a new GPT review needs a new request (chief's `jflow relaunch <author task>`, then
the author's `jflow request review`), which makes a new review task and a new run.

## The Claude review session stop

A Claude review is one session; once its `result` line is in the ledger, `step_review_stops`
(2176-2227), the last step of the tick, stops it with `claude stop` when its row is listed, not
`stopped`, with a live pid, and the turn has ended (or 10 min after the result line if still
busy); the row read just before the stop must still say so, else nothing is stopped. It writes `stop` (key `<review task>:review-stop`, reason `review-done`; `flow.json`
has a do-nothing row for it). At most 2 tries per tick, each list read and stop limited to
`REVIEW_STOP` (8 s); the candidates rotate (`review_stop_last` in the run state). Three
failed tries: one `stop-unconfirmed` escalate that does not block (`review_stop_failed`,
2229-2237).

## Status

`jflow status` lists the open GPT reviews and every run that is still alive: `gpt reviews:
N running, M stopping, K waiting (slots S)` and one line per run (`waiting`: no `gpt-run`
line yet; `running`; `stopping`: alive with a `killed` file or a closed review; `ended`:
over, outcome not taken yet).

## Limits known today

- The deadline and the kills wait while the ledger has a broken line.
- A child that stays stopped between the fork and the exec is left as an unmarked process
  that nothing ends (it does nothing either; it needs a SIGSTOP from outside in that
  window); should the tick also be killed outright before it unlocks, that child keeps the
  delivery lock until someone ends it.
- A wrapper killed from outside loses sight of unmarked orphans (those whose only link to
  the run was the wrapper).
- A run that still has a process at the deadline fails with `timeout` even when `rc` is 0
  and `review.md` is valid, so that fallback looks like a slow GPT.
- A review lost with the machine or the tick is not started again (one start per review).
- Codex reads any file the user can read.
- A usage limit is seen only as a failed run, so each review waiting at that time starts,
  fails and falls back.
- Only the last 4 KB of `out` is read for the usage-limit test.
