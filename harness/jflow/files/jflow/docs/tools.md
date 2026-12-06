# The `jflow` command

Exit codes: 0 done, 2 usage or no config, 3 refused by a check, 4 not allowed for this
identity, 5 fingerprint or SHA stale. `jflow await` only: 6 the delivery heartbeat is stale,
7 `run/hook-errors.log` grew, 8 the await was replaced or signalled.

Identity: a session with a marker acts as its role; a session whose id is in the config's
`operators`, or a shell without `CLAUDE_CODE_SESSION_ID`, is an operator (chief rights);
any other session may only read. The working folder never gives an identity.

Chief and operator:
- `jflow plan add <id> --goal G --done D.. --paths K:GLOB.. --risk normal|high [--deps P..]
  [--repo URL --base REF] [--order N] [--plan-model fable --why high-risk|unclear-deps|no-verification]
  [--rehearsal --work-root DIR] [--hold] [--legacy] [--allow-overlap PLAN WHY]`
- `jflow task add <task> --plan P --type T [--role R] [--doc FILE] [--parent T] ...`
- `jflow answer <qid> --value V --source <board id> [--head SHA]` (pr-go, no-cross and open-high: the board
  line must be the user's, name the qid and carry exactly one `<qid>=<value>` marker equal to
  `--value`; pr-go: `--head` must equal the question's head and the current HEAD)
- `jflow release <task|plan>` (blocked -> the state before; hold -> off; legacy is refused;
  a task blocked by a `fix-rounds` escalate returns to in-review and the next tick sends
  that request's fix: one more round, see `review-rules.md`),
  `jflow cancel <task|plan>`, `jflow close <plan> --why W`
- `jflow stop <task>` (finds the attempt's short `id` by `sessionId` in `claude agents --json --all`,
  runs `claude stop <id>`; reason operator, or failure when the session is not listed, the stop
  fails, or it answers "No session matching" even with rc 0),
  `jflow relaunch <task> [--model M]` (back to registered; the old attempt may no longer write;
  the delivery script launches a new attempt)
- `jflow review absent <task> --engine gpt|claude --why W`: a reviewer of the task's last
  request does not run (usage limit, token budget); writes `review-absent` and closes that
  engine's open review task, and the next tick decides on the results the request has.
  Refused (exit 3) unless the task is `in-review`, the engine is still needed, has no result
  and is not the only reviewer. Run `jflow stop <review task>` first when its session is live. A result of that engine that arrives later is not counted.
  A high-risk request whose `gpt-review-failed` escalate is older than this command has no
  `review-absent` line: run `jflow review absent <task> --engine gpt --why ...` for it.
- `jflow review decide <task> --as fix|pass [--why W] [--question QID]`: resolves the
  `review-disagree` escalate of the task's last request (the disagreement path; default rule
  in `review-rules.md`). One `review-decision` line; the next tick applies it. `fix`: the
  author is woken with every result file. `pass` (needs `--why`): pass with the finding
  deferred. Over an open High the pass is the user's: without `--question` the command
  records no decision and writes an `open-high` question to the user (this task, this
  request; options `pass`, `fix`; answered like `no-cross`, `jflow answer <qid> --value V
  --source <board id>`); with `--question <qid>` it needs that question answered `pass`. Refused (exit 3) without the escalate or when
  another decision is stored (shown); the same input again writes nothing. After a "no" to
  `no-cross`: `jflow relaunch <author task>`, and the author's new checkpoint and request
  start both reviews.
- `jflow event add --task T --ev pr-event|merged|wake [--file F] [--text X]`: a `wake` to a
  task in review-requested or in-review (or blocked while in one of them) is held (it prints `held until it leaves review`): the
  delivery script writes one `hold` line (key `<event id>:hold`) and no message or `flow` line
  until the task leaves review (fix, active, passed); then the message goes out once, in the
  tick that moved the task. `pr-event` and `merged` are never held.
- `jflow import-legacy <json>`
- `jflow await [--poll SEC] [--alert-delay SEC] [--check]`: chief's blocking wait, run as a
  background command. With unread chief items it prints all of them and exits 0 at once;
  otherwise it looks at the ledger every `--poll` seconds (default 5, minimum 0.2) and exits
  0 with the items as soon as one appears. It exits 6 when the delivery heartbeat is older
  than the limit of `jflow status` (5 minutes; no heartbeat file counts) and 7 with the new
  lines when `run/hook-errors.log` grew since the size last reported (kept with the log's
  inode in `run/chief-await-seen.json`; a log that was replaced or cut is read from its
  start). With unread items the exit is 0 and an alert waits for the next await.
  `--alert-delay SEC`: no alert ends the wait in its first SEC seconds; items still do.
  The first output line names the identity it runs as.
  Chief's await writes `run/chief-await.json` (`pid`, `sid`) and holds `run/chief-await.lock`
  while it runs, and removes the record when it ends; a record without the held lock (a
  killed await) is not a live await. A second await of the same chief session replaces the
  first: it signals it (exit 8) and takes over. An await of another session is never
  signalled: an older chief attempt's await ends itself with exit 4, and a chief session
  that is not the current attempt cannot start one. An operator (a shell, or an operator
  session) only polls and prints: no record, no lock, no seen file, so it runs next to
  chief's await without touching it.
  `--check` prints whether this session has an await armed and exits 0 (armed, with its
  pid) or 1 (none). It changes nothing; while an await of this session is starting it waits
  for it, so a check made right after an exit 8 does not say none.
- `jflow handled <id> [--note N] [--through]` for a chief mailbox item (chief or operator):
  one `chief-handled` line; an item already handled writes nothing; an id that is no item
  exits 3. `--through` marks every unread item up to and including `<id>`.
- `jflow inbox` of chief also prints `chief mailbox: N unread` and one line per unread item.
  An operator has no inbox; `jflow status` shows the count and whether an await is armed.
- `jflow effect resolve <fid> --outcome done|not-done --evidence E`

Task sessions: `jflow inbox`, `jflow handled <eid>`, `jflow reconcile --dirty none|keep|reverify|discard`,
`jflow checkpoint --evidence <path>`, `jflow wait --reason R`, `jflow request review [--rejected-high N
--rebuttal F]`, `jflow request question --to user|chief --file F`, `jflow effect begin --what
push|pr-create|rig --ref R` (one open effect per task, kind and ref; pr-create needs the
user's GO for the current request and HEAD equal to the approved head), `jflow effect done <fid>
--evidence E` (only by the attempt that began it), `jflow pr-open --pr N`, `jflow done`.
`jflow done` of a probe, eval or web task notifies chief: its `close` line is a task-done item
in chief's mailbox, naming the task and the full path of its output (the task folder when
the task names none). A task session cannot mark a chief item (`jflow handled` exits 4).
A task session (not chief, not review) ends every turn with a stop line: its own last ledger
line since its last wake (or launch) is `jflow wait`, `jflow request review` or `jflow request
question`, or `jflow done`. Reading the inbox (msg-ack) is not one. While the task is active
or fix, the Stop hook blocks a turn end without a stop line once per (wake, task state, last own
line) and names the commands. The delivery script still takes a last msg-ack, and the StopFailure
hook's `stop` line, as a stop for the wake; any other last line leaves the session unwakeable
until the idle escalate.
Every session command works only for the task's current attempt (exit 4 after a relaunch)
and not for a closed, cancelled or held task (exit 3); a `manual` task on hold may still use
the session commands, but never `jflow effect begin`.
`jflow request review` stores the table rows of `./ROUNDS.md`, the previous-round table
(`md-format.md`), on the request line and the reviewers get them; they are not checked, and
without the file the request has no table. A `ROUNDS.md` that is not a regular file is
refused (exit 3), and so is a request at a checkpoint that already has one (checkpoint again).
`jflow inbox` shows every event not yet handled or dropped, again on each call. A fix event
lists every result file of its request (`files a, b`): the review decision is made once,
when every review of the request has a result. Without a marker
it first recovers this session id's own current attempt (filling a missing ack or state and
the marker, with the attempt's n); otherwise it attaches only to a launch the delivery script
recorded for this folder that names exactly this full session id (sid), once.
`jflow pr-open` is keyed by the PR GO approval: running it again for the same approval must
name the same PR and fills only a missing state line.
PR GO (answer, expiry, wake, `effect begin --what pr-create`, `pr-open`) compares repo, base
SHA and head with the values now; any change expires the question and asks for a new review
(or escalates when the new target has no checkpoint). `jflow answer` run again with the same
input finishes a half-written answer; other input is refused and the stored answer shown.

Review sessions: `jflow result --verdict pass|fix --open-high N --file out/review.md`.

GPT reviews have no command: the delivery script starts and reads each run (`gpt-review.md`).

Anyone (read): `jflow status [--json]` (without --json, runs `status.py` next to `jflow` when it
exists), `jflow show <task|plan>`, `jflow check`, `jflow flow`, `jflow whoami`.
`jflow status` lists the GPT reviews: `gpt reviews: N running, M stopping, K waiting (slots S)`,
then one line per run (id, review task, model and effort, state, pid, since). In JSON they
are under `gpt` of `status.py --json` (`jflow status --json` is the ledger summary, without
them).
