# The ledger

One JSON object per line in `<data_root>/ledger.jsonl`, appended under `ledger.lock`.

## Writing
`jflowledger.commit(cfg, build, by, wait)` is the only writer: lock (waits: hook 2 s, `jflow` 10 s,
delivery 20 s) -> fold -> `build(state)` returns lines -> each line's transition is checked
-> one append -> fsync -> unlock. Every line has a `key` made from the line that caused it
and an action name; a key already in the ledger is skipped, so a build that died between
lines can be run again and only fills the gap; every builder that writes more than one line
also finishes the remaining lines when an earlier one is already there (plan add, answer,
head-change expiry, fix, re-request). A line that is not JSON or lacks the fields its kind
needs (`jflowledger.validate_line`, also run before writing) is broken: `jflow check` exits 3 with
the line number, and writes are refused; only an escalate may still be written
(`allow_broken=True`).

Session writes are checked inside the lock (`jflowledger.check_current`): the marker's session
id and attempt number must equal the task's last `attempt` line and no `relaunch` may follow
it, else exit 4; a closed, cancelled or held task refuses them (exit 3), except that a
`manual` task on hold (a hand-started chief or idea) still reads and handles its events. External effects
begin only in active, go-given or pr-open (pr-create: go-given only). The marker is written
only after the attempt line is in the ledger.

A launch and its task can part ways: a cancel, close, hold or relaunch may land between the
reserve lines and the new session's first command. The delivery script reads the task again
right before `claude --bg` and, under the lock, when it writes the `launch` line; a launch
that no longer has a live task gets a `reserve-expire` (why `not launched: ...` or `launched,
then void: ...`), no escalate, and the session it just started is stopped (a `stop` line with
reason operator; `stop-unconfirmed` is escalated when that cannot be done). A new session
never attaches to a reservation whose task is closed, cancelled or on hold
(`jflowledger.attach_refusal`): `jflow inbox` exits 3 and the SessionStart hook writes `stray`.

Common fields: `v` (1), `id`, `key`, `t` (KST with offset), `kind`, `by` (`{who, role, sid}`,
who = chief | operator | session | hook | deliver).

## Kinds
- `plan`: plan, goal, done_when[], paths[] (`repo-key:glob`), deps[], risk, order, repo
  (`{url, base}` or null), plan_model, plan_model_why, hold, legacy, rehearsal, work_root.
- `task`: task (`<plan>.<type>[.<n>]`), plan, type, role, risk, target (`{doc}` or
  `{repo, base}`), input[], output, parent, engine, model, effort, hold, legacy (+ cross for
  reviews).
- `attempt`: task, n, name, sid, engine, model, agent_type, cwd, source; GPT reviews carry
  queue_id and sent (always false now) instead of sid.
- `event` (`ev`): reserve (rid, name, try, for launch|wake, sid for wake), launch (rid, name,
  task, try, cwd, and sid: the full session id; without it `jflow inbox` never attaches to
  it), ack,
  wake-ack (rid, sid), reserve-expire (rid, why), reconcile (n, head, dirty), effect-begin
  (fid, what, ref, n, sid; pr-create adds qid, repo, base_sha and head), effect-done (fid, evidence),
  effect-resolve (fid, outcome, evidence), checkpoint (cid, n, target, state_fp, evidence),
  wait (reason), request (what, target, packet, rejected_high, cid, need, rounds: the
  table rows of the author's ROUNDS.md, not checked, or null), review-substitute
  (req, from, to, why), review-absent (task = the author, req, engine, why; key
  `<review task>:absent` from the delivery script, `<req>:absent:<engine>` from chief),
  review-decision (task, req, decision fix|pass, why, question, answer, files; key
  `<req>:decision`), result (review, req, verdict, open_high >= 0, target, file, cross,
  queue_id), state (from, to, why, legacy), msg (to, eid, text, file, target; a fix message also has
  files, every result file of its request, and req), deliver,
  msg-ack, msg-done, msg-drop (why stale|superseded), hold (task, cause = a chief `wake` event,
  why; key `<event id>:hold`: the event waits while its task is in review; it has no `flow`
  line until then), stop (reason, raw; reason `review-done` when the delivery script stops a Claude review
  session after its result, key `<review task>:review-stop`), gpt-run (task, queue_id, model,
  model_id, effort, folder; key `<queue id>:run`: the GPT run is started after it, once), escalate (reason,
  ref, task), close (`jflow done` of a probe, eval or web task adds notify `chief`, type and
  output, the full path of the task's output or its folder), chief-handled (item, note, about
  = the item's task; no `task` field, so it is no event of any task; key
  `<item id>:chief-handled`), pr-open (qid, head, base_sha, pr; keyed by the approval qid), relaunch (model), release (task, or plan for all its
  tasks; clears hold), stray. `gpt-window`, `gpt-sent` and `gpt-running` are lines of the old
  GPT window; they still fold, nothing writes them.
  A review task carries `req`, the id of the request line it reviews.
  A code target is `{repo, base, base_sha, head}`; a document target is `{doc, fp}`.
- `question`: qid (`Q<n>`: the highest n ever written + 1, never reused; import-legacy
  refuses a taken id; a duplicated id is reported by `jflow check` and never answered), to
  (user|chief), task, what (pr-go|open-high|no-cross|other), options[], default, target
  (pr-go: `{repo, base, base_sha, head}`), req. `answer`: qid, value, source, source_fp
  (board line fingerprint), head, req. `question-expired`: qid, why (an expired question is
  never answered).

## Chief mailbox
Derived by the fold (`State.chief_items`), not written: no `chief-item` line exists.
- An item is: every `escalate` line (kind close-note when its reason is `close-note`), every
  `question` line with `to: chief`, and every `close` line with `notify: chief` (task-done).
  A `close` line without `notify` (older lines, other task types) is not an item.
- The item id is the source line's ledger `id`.
- An item is unread until a `chief-handled` line names it (`jflowledger.chief_unread`).
  Nothing else makes it read: a chief question that was answered or expired stays unread,
  and its text shows `answered: <value>` or `expired: <why>`.
- `jflow handled <id> [--note N]` writes the mark; `--through` marks every unread item up to
  and including that one in ledger order, so an item that arrived later stays unread.

## States
registered, reserved, active, waiting, review-requested, in-review, fix, passed, go-asked,
go-given, pr-open, closed, blocked, stopped-limit, cancelled (`jflow status` shows a passed plan
task as `reviewed`). The table is `jflowledger.TRANSITIONS`. A session may never write passed,
go-asked, reserved or in-review (exit 4). Legacy state lines (import-legacy) are not checked.

## Pass (`jflowledger.can_pass`), in this order
One decision per request; `jflowledger.b_on_result` writes its lines.
1. Only the last review request counts. A review task with this task as parent, made by the
   delivery script for that request (`req`) and its target, has a result for the same `req`
   and target: a Claude result from that review's own session id (never the author's), a GPT
   result from the delivery script with the review's queue id.
2. The request's target equals the target computed now (code: repo, base SHA and head SHA;
   document: file and fingerprint). Else stale (code 5): with a checkpoint at the new target
   the tool requests a new review (carrying the same `rounds`), without one it escalates
   and blocks.
3. Every engine of the request's `need` (normal `[gpt]`, high `[gpt, claude]`) has a result,
   after the request's `review-substitute` events (e.g. GPT failed on a normal task: claude
   for gpt) and without the engines of its `review-absent` lines (a result of such an
   engine is not written and not counted). Else wait: no line.
4. Every result's open_high is an integer >= 0.
5. A result blocks when its verdict is not pass or its open_high is not 0. Every result
   blocks: fix, one state line (`<req>:fix`) and one message (`<req>:fix:msg`) with every
   result file. None blocks: the pass checks. Mixed: without a `review-decision` one
   `review-disagree` escalate and no state line; with one, fix or the pass checks.
6. The pass checks: high risk with a `cross: false` result or with `gpt` absent needs the
   user's unexpired `no-cross` yes for the same request. The passed line's `why` names an
   absent reviewer or chief's decision. A plan that passes by a decision
   registers its impl task with `deferred:<blocking result file>` among the inputs (not
   added to an impl task that already exists: the `review-decision` line is then the record).
