# Design 3: evidence

[한국어](3-evidence.ko.md) · [Shared requirements](requirements.md) · [Shared parts](common.md)

What matters most here: **verification**. A job is not a row of steps but a list of claims to confirm. It goes out when every claim has
evidence for the result as it is now, and evidence goes stale when the result changes. It is the idea of a build tool that rebuilds only
what changed.

## 1. Picture

```
claim                 evidence           evidence for         now
plan-ok               review: pass       plan a1b2            valid
checks-ok             review: pass       checks c3d4          valid
c1 --json is valid    run: pass          commit e5f6          stale (the commit is 0789 now)
c2 easy to read       user: not checked  commit 0789          on the user's list of things to look at
change-ok             none                                    open
                               ↓
              open: c1 → run,  change-ok → review
```

## 2. Who decides what is next

This design does not say. What it changes is what the gate looks at. It fits chief (design 1), the runner (design 2) and the waker
(design 5). Below it is described with the chief of design 1.

Driving a job gets simpler: look at what is open with `open`, and call the role that can close it. What code can close alone (`run`,
`ci`, a rebase without a conflict) code closes by itself.

## 3. What the gate looks at

The submit conditions are those of section 4 of the shared parts. The exit is what changes: **it goes out when nothing is open.** When
the plan changes, a commit that was already submitted is not thrown away; only the evidence that leaned on what changed is looked at again.

### Claims

| Claim | Meaning | Who closes it | When it exists |
|---|---|---|---|
| `plan-ok` | The plan fits the request and can be done | review (plan review) | When the plan was not skipped |
| `c1` … | One done criterion | Code, review or the user, by its way of checking | Always, except in a plan-only job |
| `checks-ok` | The checks can be trusted. The result from before the work (R10) is looked at too | review (work review) | When test submitted checks |
| `change-ok` | No new defect and no change nobody asked for | review (work review) | Always, except in a plan-only job |

- One work review closes `checks-ok`, the `inspect` criteria and `change-ok` together. There are no extra review sessions.
- Only code can leave `run` evidence, only review can leave evidence for `inspect` and for names ending in `-ok`, and only the user's
  answer counts as `user` evidence.
- Only a `user` criterion can go out as `not checked`.
- When the user says "look at security too this time", no step is added, just one line `security-ok`. It is one more thing for the
  review to look at, so the plan stays as it is. Adding or changing a done criterion means changing the plan.

After the PR is open there are also `ci` (closed by code), one `comment-1` per comment (closed when the fixing commit or the reply is
out) and `mergeable` (no conflict with the base; closed by code). These **block neither the exit nor the closing of the job.** They are
the to-do list after the PR. When the user merges, what is still open is recorded as open and the job is closed.

### What goes stale

This rule is the heart of the design. **Evidence holds the hashes of everything it leaned on, and it is stale as soon as one of them
differs from now.** If something is missing from the table below, the evidence stays valid even when that thing changes. So in the
test table of section 9, every cell that says "does not go stale" gets a reason.

| Evidence | Leans on |
|---|---|
| `plan-ok` | The request, the whole plan (`plan.md` and `checks.json`) |
| `checks-ok` | The check files, everything about checks in `checks.json`, the result from before the work |
| `c1` … (`run`) | The commit, the text and command of that criterion, the setup command |
| `c1` … (`inspect`, `user`) | The commit, the text of that criterion |
| `change-ok` and added ones (such as `security-ok`) | The commit, "what not to do" in the request, the boundary in the plan. For added ones also the text that says what to look at |
| `ci`, `mergeable` | The commit on the PR. For `mergeable` also the base |

Only two things survive a new commit.

- For the **same change** (shared parts, section 8), evidence by review and by the user moves over to the new commit. `run` and `ci` are
  done again. In a job without any `run`, everything is looked at again.
- In a **research document**, the items of evidence under a criterion lean on a section and not on the commit (see below).

A review looks only at what is stale, as a difference from the last result for which it was valid. When a `user` criterion the user had
passed goes stale, it becomes `not checked (pass on an earlier commit)` and returns to the briefing list. It does not hold the job up.

### Research jobs

The criteria of a research job always include "every conclusion has a source" (`inspect`). Each conclusion has one item of evidence: the
source, the quoted sentence and the label of the section the conclusion is in. A label is a fixed name attached to a heading, so it moves
with the section. When one section changes, the criterion goes stale, but only the items of that section have to be opened again. An item
without a label leans on the whole document.

## 4. API

The commands are those of design 1, with `open` in place of `status`. For each open claim it shows who can close it, what has to be there
first and which limits are left. Roles still leave only `out.json`; code turns it into evidence.

Of the records, `submitted`, `submit.failed` and `review.done` are replaced by `claims.set` (the claims are settled), `result.fixed` (a
result is pinned) and `evidence`. The others are those of the shared parts.

```json
{"kind": "evidence", "job": "A", "claim": "c1", "way": "run", "result": "pass",
 "on": {"commit": "0789", "criterion": "5c1e", "setup": "77d0"}, "detail": "json_valid.sh exit 0"}
```

Round limits are not counted per claim. Otherwise eight criteria could fail in turn without ever reaching a limit. As in section 7 of the
shared parts, a submission with at least one failure counts once, and a review session counts once.

## 5. Adding a tool

It depends on what is chosen to drive the job. This design asks for nothing more.

## 6. Flexibility

Any order is fine as long as every claim gets closed. For a small job, work can finish first and the plan can be matched to it. Something
new to look at is one line. **Removing** a claim, or lowering its way of checking to `user`, always goes to the user, because that is a
decision to verify less.

## 7. The same day

| Time | A (`code`) | B (`research`) |
|---|---|---|
| 23:00 | `open`: only `plan-ok` can be closed; the others need a submitted commit first | Same. All three criteria are `inspect`, so there is no `checks-ok` |
| 00:00 | `plan-ok` is closed. Test and work start together | Review opens the sources. One conclusion has a wrong source, and only that section is fixed. The items of that section and `change-ok` have to be looked at again. It goes out through `file` |
| 00:30 | `fail` evidence on `c1`. Work is resumed | |
| 01:00 | The new dependency is allowed. The plan changed, so `plan-ok` goes stale and only the changed part is reviewed again. The checks are the same, so `checks-ok` is not affected | |
| 02:00 | Depends on what drives the job (with design 1, the limits of design 1) | Finished |
| 06:00 | (If it went on) the work review closes `checks-ok` and `change-ok`, and the PR opens. `ci` gets a `fail`. The fixing commit makes the criteria and `change-ok` stale; what changed is looked at again and it goes out. `ci` is closed | |
| 10:00 | The "things to look at" in the briefing are exactly the evidence that is `not checked`: `c2` | Finished job |
| 14:00 | `mergeable` opens and code rebases. It is the same change, so only `run` and `ci` are done again and it goes out. `comment-1` is closed by the fixing commit (which puts `c2` back on the list), `comment-2` by the rebuttal | |

## 8. Requirements

| Requirement | Mark | How |
|---|---|---|
| R1, R14, R21, R23 | By choice | See the table of design 1, 2 or 5, whichever drives the job |
| R2 | Card | The order follows from "what has to be there first" |
| R3 | Code | Starts are not blocked. Nothing goes out while something is open. Who decides what is next is by choice |
| R4 | Code | End of section 4 |
| R5 | Code | A new chief knows from `open` alone what is left |
| R9, R10, R11, R13 | Code | Stronger than the shared parts: it also knows which result the evidence belongs to |
| R25 | 1,550 lines | Plus what drives the job: 1,590 lines with design 1, 1,750 with design 5, 1,820 with design 2 |

## 9. Direction for the implementation

Add claims and the staleness rule (200 lines) to the shared parts and take out the part of the exit that looks at steps (50 lines). `open`
is a pure function of the ledger and the current results.

| Order | Build | Done when |
|---|---|---|
| v2-1 | `open` and the staleness rule | The table of everything that can change (each field of the request and of `checks.json`, `plan.md`, check files, commit, base) against every kind of evidence has no empty cell, and each cell has a test made with a real git repository. For every combination of skipped steps there is a test that reaches the exit |
| v2-2 | The rest of the shared parts, two tool files | A small code job runs to the end with both tools |
| v3 | `ci`, comments, section labels in research documents, the other practice jobs | The day in section 7 runs as written with a fake tool |
| v4 | Nodes, then the vault | As in design 1 |

**Check first:** go through the day in section 7 with a ledger written by hand. Look for both: evidence that should have gone stale and did
not, and evidence that went stale without need and causes more reviews.

## 10. Weak points

- If what a piece of evidence leans on is written down wrongly, something unchecked looks checked. It fails more quietly than a design with
  steps. The tests of v2-1 are what keeps this design alive.
- Even after a clean rebase, review evidence can stay valid and be wrong when the base changed the behaviour of another file. It is
  protected only as far as `run` and CI protect it.
- Even a small fix to the commit means another review. Rounds can increase even when only the difference is looked at.
- "Which step is it at?" has no one-word answer.

**When not to choose it:** if almost all jobs are small code changes and there is rarely anything to do after the PR, a gate that looks at
steps is enough.
