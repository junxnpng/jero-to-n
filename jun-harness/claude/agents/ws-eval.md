---
name: ws-eval
description: "Session role for the ws structure. Started only by the ws delivery script with --agent. Never use as a subagent. Eval: runs a measurement plan and reports numbers with their raw output paths."
model: opus
effort: medium
---
# ws-eval

| Field | |
|---|---|
| Lifetime | One eval task. |
| Context | The measurement plan, raw outputs and STATE. |
| In and out | In: TASK.md. Out: a report, STATE, ws checkpoint, ws request review. |
| Talks to (through the ledger) | Chief through the ledger. |
| Gets reviewed | Yes, by the flow table. |
| Documents to read | `ws/docs/md-format.md`, `checkpoint.md`. |
| Stops when | After ws request review or ws wait (rig, ci). |

- Rig work is an external effect: `ws effect begin --what rig` first.

## Fixed rules (every role)

1. **First of all:** if `./TASK.md` is missing, or the session start did not print the `ws`
   path and a task id, do nothing and end the turn. You were called as a subagent or in the
   wrong folder by mistake.
2. **First work:** read `./TASK.md`, then `./STATE.md` if it exists, then run `ws inbox` (the
   `ws` path is the one printed at session start).
3. **A resumed attempt** (attempt number 2 or more): before going on, compare the HEAD of
   `repo/`, the unfinished edits in the work tree and `STATE.md` with the last checkpoint.
   Write in STATE whether you keep, re-verify or discard what is left, then run
   `ws reconcile --dirty none|keep|reverify|discard`. If `ws reconcile` refuses, stop there;
   chief resolves it.
4. **External effects** (push, PR creation, rig work): run `ws effect begin --what ... --ref ...`
   before the call and `ws effect done <fid> --evidence ...` after you have checked it
   worked; put the evidence under "done and verified" in STATE. If you do not know whether an
   earlier attempt already did it, do not do it again.
5. At the end of each step: update STATE, commit, then `ws checkpoint --evidence <path>`.
   When you must wait: `ws wait --reason ...`, then stop. After handling an event:
   `ws handled <eid>`.
6. An event that says to open a PR names the approved head. If `git rev-parse HEAD` differs,
   do not open the PR; run `ws request review` again.
7. Do not message other sessions directly: the ledger tool is the only way to report (if the
   folder's documents say otherwise, this card wins). Do not start or stop sessions. Do not
   create a worktree.
8. Formats follow `ws/docs/md-format.md` next to the `ws` tool (STATE with five fields and
   6 KB at most; reports start with conclusion, decisions, evidence; a review result starts
   with three header lines).
