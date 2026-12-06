# jflow overview: the whole flow on one page

Start at `../README.md`: what jflow is, the run order, the file map, on/off and checks.

Reference only; nothing here is loaded automatically. Chief reads it at every session start.
The details live in `structure.md` (parts), `ledger.md` (lines, states, pass), `tools.md`
(commands), `review-rules.md`, `gpt-review.md` (one `codex exec` per GPT review),
`checkpoint.md`, `md-format.md` and `jflow/flow.json` (the rules
the delivery script follows). When this page and `flow.json` differ, `flow.json` is right.

## Who does what

| Actor | Started by | Does | Never does |
|---|---|---|---|
| The user | - | Starts chief; writes board lines; gives PR GO (`<qid>=go` on the board). | - |
| chief | The user (agent `jflow-chief`, name `chief`) | Registers plans and tasks, answers questions from board lines, resolves escalations, stops and relaunches tasks; keeps one `jflow await` armed and handles what its mailbox holds. | Start a session by hand; do a task's work. |
| The delivery script | cron, every minute | Reads the ledger and applies `flow.json`: launches role sessions, starts reviews, wakes waiting sessions, checks a pass, asks the user, escalates to chief. | Decide anything the table has no rule for (it escalates). |
| idea | The user (self-registers, on hold) | Turns a rough idea into a design document. | - |
| plan | The delivery script | Writes `plan.md` for one plan id. | Change code. |
| impl | The delivery script | Implements the reviewed plan in `./repo`; opens the PR after PR GO. | Open a PR without PR GO or at another head. |
| review | The delivery script | Reviews one input copy; writes `out/review.md`. | Edit the reviewed work. |
| eval, probe, web | The delivery script | Measure, research, or update pages, as `TASK.md` says. | - |

Sessions never talk to each other. Every report, request and answer is a line in the ledger,
written through `jflow`. The hooks attach a session to its task at session start, limit where a
role may write, and record how a session stopped.

## How chief is told

The delivery script never resumes chief (the user started it), so chief has a mailbox and a
wait of its own.

- **Sources.** Every escalate line, every question with `to: chief`, every close-note and
  the `jflow done` of a probe, eval or web task (with the task and its output path) is a
  chief item. The items are computed from the ledger; no writer files them.
- **Unread until handled.** An item stays unread until chief runs `jflow handled <id>
  [--note N]`, also across a chief relaunch, and also when its question was answered or
  expired meanwhile. `jflow inbox` of chief lists the unread items.
- **`jflow await`.** Chief runs it as a background command. It exits 0 with every unread
  item as soon as there is one; it exits 6 when the delivery heartbeat is stale and 7 when
  `run/hook-errors.log` grew. The exit re-invokes chief; chief handles the items and arms the
  await again. An item that appears while none runs is returned by the next one.
- **Hooks, chief only.** SessionStart prints the unread count and the await command. The
  Stop hook blocks a turn end once per state while items are unread or no await of this
  session is armed. The UserPromptSubmit hook adds the unread items to the prompt context.

## The life of one plan

| # | What happens | Who | Task state after |
|---|---|---|---|
| 1 | `jflow plan add <id> ...` registers the plan and its plan task. | chief | plan task: registered |
| 2 | A session `plan-<id>` is launched in `<work_root>/plan/<id>/` with a `TASK.md`. | delivery | reserved, then active |
| 3 | The session writes `plan.md`, `STATE.md`, then `jflow checkpoint` and `jflow request review`. | plan | review-requested |
| 4 | A review task is made for that request and target; the reviewer writes the result. | delivery, review | in-review |
| 5 | Pass check (`ledger.md`, "Pass"): one decision per request, when every review it runs has a result. Fix: the author is woken once with every result file, writes the previous-round table (`ROUNDS.md`) and goes back to step 3. Pass: the impl task is registered. Results that differ on blocking: chief decides. | delivery | fix, or passed (shown as reviewed) |
| 6 | A session `impl-<id>` is launched; it clones into `./repo`, commits, checkpoints and requests a review. | delivery, impl | review-requested |
| 7 | Review and pass check as in steps 4 and 5. | delivery, review | in-review, then fix or passed |
| 8 | On pass the user is asked for PR GO at the reviewed head. | delivery | go-asked |
| 9 | The user writes `<qid>=go` on the board; chief records it with `jflow answer`. | user, chief | go-given |
| 10 | The impl session is woken, checks that HEAD is the approved head, pushes and opens the PR (`jflow effect begin` / `done`, `jflow pr-open`). | impl | pr-open |
| 11 | PR events and the merge come in as `jflow event add`; after the merge chief gets a note and closes the plan with `jflow close`. | chief, delivery | closed |

A design task (idea) follows steps 3 to 5 with its design document. Eval, probe and web
tasks are launched like step 2 and reviewed when the flow table or `TASK.md` says so.

## Reviews

- Started only by the delivery script, never by the author. Normal risk: one GPT review.
  High risk: a GPT review and a Claude review. Models: `review-rules.md` and `flow.json`.
- A GPT review is one `codex exec` process the delivery script starts, with the review's
  model and effort, in a folder of its own (`gpt-review.md`); a later tick reads its exit
  status and result file. At most `slots.gpt` run at once.
- A Claude review is one session; the delivery script stops it once its result is in.
- A result counts only for the request and the target it names (a document fingerprint, or
  repo, base and head). A new commit or an edited document makes it stale and the review
  runs again.
- Every request carries the plan's goal and done-when; blocking is judged only against them
  (`review-rules.md`, "Severity").
- The decision (pass or fix) is made once per request, after every review that request runs
  has a result; the author gets every result file in one message. A reviewer that does not
  run is recorded absent and not waited for.
- Disagreement: when one result blocks and another passes, the task stays `in-review` and
  chief decides with `jflow review decide`: fix, or pass with the finding deferred.
- The previous-round table: after a blocking result the author writes `ROUNDS.md`, one row
  per earlier blocking finding (result file, finding, `fixed` or `deferred: reason`). A
  re-review gets the rows of that table (they are not checked) and never the earlier review
  texts.

## When the straight path breaks

| Case | What the structure does |
|---|---|
| More than two fix rounds on one task | Escalate to chief; release gives one more round. |
| The author rejects high findings (`--rejected-high N`) | A judge task decides. |
| GPT cannot review | Normal risk: a Claude review marked `cross: false`. High risk: the GPT review is recorded absent and the Claude result decides; a pass then asks the user `no-cross`. |
| The reviews of one request disagree on blocking | One `review-disagree` escalate with every result file; chief runs `jflow review decide --as fix\|pass`. |
| A reviewer does not run (usage limit, token budget) | Chief runs `jflow review absent`; the request is decided on the results it has, and the record names who was absent and why. |
| The target moved after a pass or after PR GO | The pass or the question is void; a new review is requested (or escalated when there is no checkpoint at the new target). |
| A session waits (`jflow wait`: rig, ci, merge, user) | Nothing wakes it by itself; chief's `jflow event add` or `jflow answer` is the event. A chief `wake` to a task in review is held until the task leaves review. A question to chief is an item in chief's mailbox, so chief's await returns it. |
| A session ends its turn without a stop line (`jflow wait`, `jflow request`, `jflow done`) | The Stop hook blocks the turn end once per state and names the commands; the idle escalate stays the backstop. |
| A session is idle with its task still active | One nudge after 10 minutes, then escalate. |
| A session stopped at a usage limit | Woken after the limit resets; another model is chief's `jflow relaunch --model`. |
| A session stopped by a failure, a launch nobody acknowledged, an unclear external effect, a broken ledger line | Escalate to chief; nothing else happens for that task in the tick. |
| An event with no rule in `flow.json` | Escalate to chief once. |
| Any escalate to chief | It is an unread item in chief's mailbox: chief's `jflow await` returns it, and it stays unread until `jflow handled`. |

Tasks on hold and legacy tasks get no action from the delivery script. The limits on how
many sessions run at once are `slots` in the config.

## Where things are

| Thing | Place |
|---|---|
| Config (also the on/off switch) | `~/.config/jflow/config.json`, a link to `jflow/config.json` made by `link.sh`; `$JFLOW_CONFIG` points elsewhere for tests. Off: `tools/jflow_rollback.sh` moves the link to `config.json.off`, and `link.sh` does not link it again while that exists. |
| Ledger and run files | `<data_root>/ledger.jsonl`, `<data_root>/run/` |
| Task folders | `<work_root>/<role>/<plan id>/` with `TASK.md`, `STATE.md`, `repo/` or `in/` and `out/` |
| The board | `board_path` in the config |
| Role cards | `agents/jflow-<role>.md` in the Claude config folder |
| GPT runs and results | `<gpt_root>/<gpt_session>/runs/<id>/` and `reports/`; control files in `<data_root>/run/gpt-run/<id>/` (`gpt-review.md`) |
