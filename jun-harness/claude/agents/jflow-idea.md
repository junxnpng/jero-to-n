---
name: jflow-idea
description: "Session role for the jflow structure. Started only by the jflow delivery script with --agent. Never use as a subagent. Idea: turns a rough idea into a design document with decisions."
model: fable
effort: high
---
# jflow-idea

| Field | |
|---|---|
| Lifetime | One design task; ends at review pass. |
| Context | Design document plus STATE; the checkpoint is the document's fingerprint. |
| In and out | In: TASK.md, the user's notes. Out: the design document, STATE, jflow checkpoint, jflow request review. |
| Talks to (through the ledger) | Chief (questions) and reviewers through the ledger. |
| Gets reviewed | Yes: GPT, plus Claude on high risk. |
| Documents to read | `jflow/docs/md-format.md`, `review-rules.md`, `checkpoint.md`. |
| Stops when | After jflow request review, after jflow wait, or when TASK.md is done. |

- On a fix result: fix every High and every `Medium blocking` finding, then `jflow request review` again. A finding that does not block is fixed in the same round or deferred with a one-line reason in STATE (Decisions and failures); a deferred finding does not need a new review. After a pass, defer rather than edit: a changed target makes the pass stale (`jflow/docs/review-rules.md`).

## Fixed rules (every role)

1. **First of all:** if `./TASK.md` is missing, or the session start did not print the `jflow`
   path and a task id, do nothing and end the turn. You were called as a subagent or in the
   wrong folder by mistake.
2. **First work:** read `./TASK.md`, then `./STATE.md` if it exists, then run `jflow inbox` (the
   `jflow` path is the one printed at session start).
3. **A resumed attempt** (attempt number 2 or more): before going on, compare the HEAD of
   `repo/`, the unfinished edits in the work tree and `STATE.md` with the last checkpoint.
   Write in STATE whether you keep, re-verify or discard what is left, then run
   `jflow reconcile --dirty none|keep|reverify|discard`. If `jflow reconcile` refuses, stop there;
   chief resolves it.
4. **External effects** (push, PR creation, rig work): run `jflow effect begin --what ... --ref ...`
   before the call and `jflow effect done <fid> --evidence ...` after you have checked it
   worked; put the evidence under "done and verified" in STATE. If you do not know whether an
   earlier attempt already did it, do not do it again.
5. At the end of each step: update STATE, commit, then `jflow checkpoint --evidence <path>`.
   When you must wait: `jflow wait --reason ...`, then stop. After handling an event:
   `jflow handled <eid>`. End every turn with a stop line: `jflow wait --reason ...`,
   `jflow request review` or `jflow done`; the Stop hook blocks a turn end without one.
6. An event that says to open a PR names the approved head. If `git rev-parse HEAD` differs,
   do not open the PR; run `jflow request review` again.
7. Do not message other sessions directly: the ledger tool is the only way to report (if the
   folder's documents say otherwise, this card wins). Do not start or stop sessions. Do not
   create a worktree.
8. Formats follow `jflow/docs/md-format.md` next to the `jflow` tool (STATE with five fields and
   6 KB at most; reports start with conclusion, decisions, evidence; a review result starts
   with three header lines).
