# The ledger

One JSON object per line in `<data_root>/ledger.jsonl`, appended under `ledger.lock`.

## Writing
`wsledger.commit(cfg, build, by, wait)` is the only writer: lock (waits: hook 2 s, `ws` 10 s,
delivery 20 s) -> fold -> `build(state)` returns lines -> each line's transition is checked
-> one append -> fsync -> unlock. Every line has a `key` made from the line that caused it
and an action name; a key already in the ledger is skipped, so a build that died between
lines can be run again and only fills the gap; every builder that writes more than one line
also finishes the remaining lines when an earlier one is already there (plan add, answer,
head-change expiry, fix, re-request). A line that is not JSON or lacks the fields its kind
needs (`wsledger.validate_line`, also run before writing) is broken: `ws check` exits 3 with
the line number, and writes are refused; only an escalate may still be written
(`allow_broken=True`).

Session writes are checked inside the lock (`wsledger.check_current`): the marker's session
id and attempt number must equal the task's last `attempt` line and no `relaunch` may follow
it, else exit 4; a closed, cancelled or held task refuses them (exit 3), except that a
`manual` task on hold (a hand-started chief or idea) still reads and handles its events. External effects
begin only in active, go-given or pr-open (pr-create: go-given only). The marker is written
only after the attempt line is in the ledger.

Common fields: `v` (1), `id`, `key`, `t` (KST with offset), `kind`, `by` (`{who, role, sid}`,
who = chief | operator | session | hook | deliver).

## Kinds
- `plan`: plan, goal, done_when[], paths[] (`repo-key:glob`), deps[], risk, order, repo
  (`{url, base}` or null), plan_model, plan_model_why, hold, legacy, rehearsal, work_root.
- `task`: task (`<plan>.<type>[.<n>]`), plan, type, role, risk, target (`{doc}` or
  `{repo, base}`), input[], output, parent, engine, model, effort, hold, legacy (+ cross for
  reviews).
- `attempt`: task, n, name, sid, engine, model, agent_type, cwd, source; GPT reviews carry
  queue_id and sent instead of sid.
- `event` (`ev`): reserve (rid, name, try, for launch|wake, sid for wake), launch (rid, name,
  task, try, cwd, and sid: the full session id; without it `ws inbox` never attaches to
  it), ack,
  wake-ack (rid, sid), reserve-expire (rid, why), reconcile (n, head, dirty), effect-begin
  (fid, what, ref, n, sid; pr-create adds qid, repo, base_sha and head), effect-done (fid, evidence),
  effect-resolve (fid, outcome, evidence), checkpoint (cid, n, target, state_fp, evidence),
  wait (reason), request (what, target, packet, rejected_high, cid, need), review-substitute
  (req, from, to, why), result (review, req, verdict, open_high >= 0, target, file, cross,
  queue_id), state (from, to, why, legacy), msg (to, eid, text, file, target), deliver,
  msg-ack, msg-done, msg-drop (why stale|superseded), stop (reason, raw), escalate (reason,
  ref, task), close, pr-open (qid, head, base_sha, pr; keyed by the approval qid), relaunch (model), release (task, or plan for all its
  tasks; clears hold), gpt-window, stray.
  A review task carries `req`, the id of the request line it reviews.
  A code target is `{repo, base, base_sha, head}`; a document target is `{doc, fp}`.
- `question`: qid (`Q<n>`: the highest n ever written + 1, never reused; import-legacy
  refuses a taken id; a duplicated id is reported by `ws check` and never answered), to
  (user|chief), task, what (pr-go|open-high|no-cross|other), options[], default, target
  (pr-go: `{repo, base, base_sha, head}`), req. `answer`: qid, value, source, source_fp
  (board line fingerprint), head, req. `question-expired`: qid, why (an expired question is
  never answered).

## States
registered, reserved, active, waiting, review-requested, in-review, fix, passed, go-asked,
go-given, pr-open, closed, blocked, stopped-limit, cancelled (`ws status` shows a passed plan
task as `reviewed`). The table is `wsledger.TRANSITIONS`. A session may never write passed,
go-asked, reserved or in-review (exit 4). Legacy state lines (import-legacy) are not checked.

## Pass (`wsledger.can_pass`), in this order
1. Only the last review request counts. A review task with this task as parent, made by the
   delivery script for that request (`req`) and its target, has a result for the same `req`
   and target: a Claude result from that review's own session id (never the author's), a GPT
   result from the delivery script with the review's queue id.
2. The request's target equals the target computed now (code: repo, base SHA and head SHA;
   document: file and fingerprint). Else stale (code 5): with a checkpoint at the new target
   the tool requests a new review, without one it escalates and blocks.
3. No result says fix.
4. Every result's open_high is an integer >= 0 and equals 0.
5. The request's `need` (normal `[gpt]`, high `[gpt, claude]`) is covered, after the
   request's `review-substitute` events (e.g. GPT failed on a normal task: claude for gpt).
   High risk with a `cross: false` result needs the user's unexpired `no-cross` yes for the
   same request.
