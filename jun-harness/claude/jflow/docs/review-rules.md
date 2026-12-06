# Review rules

- Each review is one new process or session, with no memory of an earlier one: a GPT review
  is one `codex exec`, a Claude review one session, which the delivery script stops after
  its result.
- Reviews are started by the delivery script, never by the author. Plan and design: GPT
  (Astra, medium); impl: GPT (Sol, high); high risk adds a Claude (fable) review. When GPT
  cannot review at all: normal risk gets a Claude review marked `cross: false`, and the
  delivery script records `review-substitute` (from gpt, to claude) for that request; high
  risk records the GPT review absent ("A reviewer that does not run" below).
- Every review request carries the author task's registered goal and done-when (the plan
  line; the done-when as a numbered list) next to the document or the diff. The reviewer
  does not need the author's folder to know them.
- The reviewer reads only its input copy (`in/`) and writes only `out/review.md`, whose first
  three lines are:
  ```
  verdict: pass|fix
  open_high: <n>
  target: <doc fingerprint or head SHA>
  ```
- The GPT reviewer reads the files its body file names (the document, or `repo/` read only)
  and writes `review.md` in its run folder, with the same three lines first; the delivery
  script copies it to `reports/`. Run, folders and failures: `gpt-review.md`.
- A result counts only for the request (`req`) and the target it names. A changed document,
  a new commit or a moved base makes it stale; the review runs again. `open_high` is an
  integer >= 0, and a pass needs 0.

## Severity

- Severity decides the verdict:

  | Severity | Effect |
  |---|---|
  | High | Blocks: `verdict: fix`, counted in `open_high`. High is only this: the work breaks the goal or a done-when item of the request, loses data, or opens a security hole. |
  | Medium | Blocks only when it breaks the stated goal or done-when of the work; the reviewer then writes the severity as `Medium blocking`, with the number of the done-when item. Otherwise it is listed and does not block. |
  | Low | Never blocks. Listed only. |

  `verdict: fix` only when there is a High or a blocking Medium; otherwise `verdict: pass`,
  with the Medium and Low findings still listed. `open_high` counts open High findings only,
  so a blocking Medium alone is `verdict: fix` with `open_high: 0`.
- What blocking is judged against:
  1. Blocking is judged only against the goal and done-when lines of the request.
  2. Text the document adds beyond them (extra promises, its own acceptance lists,
     procedures) is not a basis for blocking; a flaw there is Medium or Low.
  3. High: the work breaks the goal or a done-when item, loses data, or opens a security
     hole. Nothing else is High. Medium blocking: one named done-when item fails in a
     stated, realistic case. A failed item is High when the goal or the item fails in the
     main case or in every case, and Medium blocking when it fails only in a stated special
     case.
  4. A plan or design review does not block on step-by-step operational commands (exact
     command lines, rollout, restart or recovery steps) unless a done-when item names them.
  5. Precedence: actual data loss or a security hole is High wherever it sits, also in text
     the document adds (2) or in an operational step (4). Statements 2 and 4 never lower
     it. The finding must state the concrete case (which data is lost, or which hole
     opens); a missing or vague procedure is not data loss.

## Decision

- One decision per request, made by the delivery tick (`jflowledger.can_pass`) only when
  every review the request runs has a result. Until then the task stays `in-review` and
  nobody is woken. A request that needs one reviewer (normal risk) is decided on that one
  result.
- A result blocks when its verdict is `fix` or its `open_high` is not 0. Every result
  blocks: fix. None blocks: pass. Some block and some do not: disagreement (below).
- A fix wakes the author once, with one message that names every result file of the request
  (blocking ones first, the passing ones too).
- The author, on a fix result: read every result file; fix every High and every
  `Medium blocking` finding, then request the review again. A finding that does not block
  is fixed in the same round or deferred with a one-line reason under "Decisions and
  failures" in STATE; a deferred finding does not need a new review. Low findings may be
  left without a reason. A pass stays a pass only while its target is unchanged (the rule
  above), so after a pass defer rather than edit.
- More than two fix rounds on one task are escalated: a request decided `fix` while the task
  already had two fix rounds writes one `fix-rounds` escalate (keyed by the request) and
  blocks the task; the fix message is not sent. `jflow release <task>` then sends that fix
  (the next tick writes `fix` and the one message, and held events go out), which is one
  more round. Each later request decided `fix` escalates and blocks again; a pass is never
  escalated.
- A request with `--rejected-high N > 0` goes to a judge.

## A reviewer that does not run

- The decision never waits for a reviewer that does not run. Such a reviewer is a
  `review-absent` line (author task, request, engine, why); it takes that engine out of
  what the request needs, and the passed line or the fix message names it
  (`reviews passed (gpt absent: limit)`).
- Written by the delivery script when a GPT review fails on a high-risk request (usage
  limit, timeout, no valid result file), and by chief with
  `jflow review absent <task> --engine gpt|claude --why W` (usage limit, token budget).
  The command is refused for the only reviewer of a request and for a reviewer that
  already has a result. Normal risk keeps the substitute (first section).
- A high-risk pass without a cross-vendor result (a `cross: false` result, or GPT absent)
  still needs the user's yes to the `no-cross` question of that request. Claude absent and
  a GPT pass asks nothing. A fix asks nothing. After a "no", chief runs
  `jflow relaunch <author task>`; the author writes a new checkpoint and requests the
  review again, which starts both reviews (a checkpoint that already has a request is
  refused).

## Disagreement

- When the results of one request differ on blocking (one has a High or a
  `Medium blocking`, another passes with no blocking finding), the task is not set to fix.
  Chief gets one `review-disagree` escalate that names every result file; the task stays
  `in-review`.
- Chief resolves it with `jflow review decide <task> --as fix|pass`; the command writes one
  `review-decision` line and the next tick applies it:
  - `--as fix`: the fix of "Decision", with every result file.
  - `--as pass --why W`: pass with the finding deferred. For a plan task the impl task's
    inputs name the blocking result file (`deferred:<file>`); impl handles or lists it.
    Over an open High the pass is the user's to give: without `--question` the command
    writes no decision and asks the user (an `open-high` question of this task and this
    request, options `pass` and `fix`); with `--question <qid>` it is accepted only for
    that question, answered `pass` from the user's board line.
- Chief's default rule (`~/chief/plans/review-decision-policy.md`): a Medium or Low
  disagreement follows the passing reviewer, `--as pass` with the finding deferred to impl;
  a High disagreement is asked of the user (`--as pass --why W` asks), whose answer chief records
  (`--as fix`, or `--as pass --why W --question <qid>`).

## Previous rounds

- A re-review gets a previous-round table and never the earlier review texts, so each
  review stays independent and one-shot.
- The author writes it as `./ROUNDS.md` (format: `md-format.md`): one row per earlier
  blocking finding, with its result file and the handling, `fixed` or
  `deferred: <reason from STATE>`. `jflow request review` stores its table rows (the
  lines that start with `|`; no other text of the file) on the request line (`rounds`) and
  the delivery script copies them into every review request of that round. The rows are
  passed on, not checked: a missing `ROUNDS.md` is allowed, and a later request without
  one says that no table was given.
- The reviewer, given the table: check that each `fixed` row is fixed; do not block again
  on a `deferred` row unless it breaks the goal or done-when; review everything else
  independently, as a first review. The result files are named for the record and are not
  opened.
- A request the tick makes itself after a target change carries the table of the request
  before it.
