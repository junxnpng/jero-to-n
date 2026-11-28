# Checkpoints and resumed attempts

- `ws checkpoint --evidence <path>` binds, under one `cid`, the target (a document task:
  `{doc, fp}` with fp = first 16 hex of the file's sha256; a code task: `{repo, base, head}`
  from `repo/`), the fingerprint of `STATE.md` and the evidence path.
- `ws request review` needs a checkpoint at the target computed now (doc: same fp; code: same
  head). A document task needs no `repo/`.
- Attempt 2 or later must run `ws reconcile --dirty ...` before `ws checkpoint` or
  `ws request`. Reconcile refuses (exit 3, one escalate, task blocked) while an earlier
  attempt has an `effect-begin` with neither `effect-done` nor chief's `effect-resolve`.
- External effects (push, PR creation, rig work): `ws effect begin` before, `ws effect done`
  after checking it worked. When unsure whether it happened, never redo it.
