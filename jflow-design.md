# jflow design: the three versions, the principles, and the engine-free shape

This page is the reference for reworking jflow so that any company's model and agent tool can
run it. It has three parts, kept apart on purpose:

1. **Analysis**: what the three versions of jflow are, measured from their code.
2. **Principles**: what the user decided matters, with where each was said. These are decided.
3. **The engine-free shape**: what was built from them on 2026-12-22. These are proposals made
   while the user was away ("take the recommended option for every question"); none of them is
   confirmed until the user reviews them.

The Korean version is `jflow-design.ko.md`.

## 1. Analysis

| | Original jflow (`main`, `harness/jflow/`) | jflow3 (`main`, `harness/jflow3/`) | jflow before this change (`from-zero-base`) |
|---|---|---|---|
| Who moves a job forward | A delivery script run by cron every minute, following a rule table (`flow.json`) | The chief session, following its card | The chief session, following its card |
| Code | About 8,000 lines: `deliver.py` 2,363, `jflow` 1,512, `jflowledger.py` 1,705, six hooks 1,274, `status.py` 322 | 160 lines (`jflow3-clone`) | About 970 lines: `jflow.py` 500 and three helpers |
| Cards and documents | 8 role cards (about 440 lines) and 8 documents (about 900 lines) | 4 cards, 570 lines (chief 398) | 5 role cards and 2 flow cards, about 1,160 lines (chief 565) |
| Ledger | One writer (`jflowledger.commit`) under a lock; every line checked against its kind; keys make a retry idempotent | Lines appended by the sessions with a shell one-liner | Same as jflow3; `jflow` checks only the gates (`submit`, `check-exit`, `export`) |
| Other models | A GPT review per request through `codex exec` (`gpt_run.py`), next to a Claude review | A Codex review session (engine `codex`, review only) | `engine: codex` for all role sessions of a job; chief stays Claude |
| Where the engine is written | Deep in `deliver.py`: `claude --bg`, `claude agents`, `codex exec` | Chief card | Chief card: about 80 lines for Claude sessions and 65 for Codex sessions; `jflow.py` writes `.claude/settings.json`; `build_codex_agents.py` turns cards into Codex profiles |

What each one taught:

- **Original jflow**: a script that decides every step is exact, but it grew to 8,000 lines
  and every new case became a new rule, a new state and a new hook. It could not be changed
  quickly, and it was tied to Claude Code's session commands in many places. Its one writer for
  the ledger, with a check of each line, was its strongest part.
- **jflow3**: a chief session that reads the ledger and decides is small and easy to change.
  Its weak points were that the implementing session wrote and passed its own tests, that
  ledger lines were not checked, and that it ran on Claude only.
- **jflow before this change**: jflow3's shape plus gates in a script (submit, exit), a test
  step run by another session, limits, a research flow, nodes, Codex as a second engine and a
  vault exit. The steps and gates hold for any engine. What does not: the chief card holds the
  command lines of two tools, the policy holds Claude model names, a script writes a Claude
  settings file, and a converter writes Codex profiles. A third tool would need a third copy
  of each.

## 2. Principles (decided by the user)

| # | Principle | Where it was said |
|---|---|---|
| P1 | Do not depend on one company; keep the freedom to change tools. | Rejecting Claude Code workflows: "too Claude-dependent, too little freedom"; 2026-12-22: "do not leave it to one company: fix the whole concept, and let each company's model build its part from it" |
| P2 | Define the ledger, the roles and the interface between them; models exchange through that interface. | 2026-12-22 |
| P3 | Rules (what is forbidden) and the scripts that check them are common; only where to attach them differs per tool, and the model decides that. | 2026-12-22, about hooks |
| P4 | Keep the code small. | 2026-12-22: "it will grow too much code, like the old jflow"; the 500-line limit of `jflow.py` |
| P5 | The script checks gates; the chief session decides the next step. | `plan1.md` section 3: the check program decides no step |
| P6 | One skeleton for every flow: plan, plan review, work, work review, exit. Types are labels; the program does not look at them. | `plan1.md` section 3 |
| P7 | Exits need receipts: plan approval, verification and work review approval of that exact commit or file. | `plan1.md` section 3 |
| P8 | No permission dialogs. What must not run is skipped and recorded, and shown at the end. Defaults and limits let a job run overnight. | Settings decisions; the overnight defaults |
| P9 | Tests and work are written by different sessions. | The test step decision |
| P10 | Limits are numbers: 3 restarts or change requests per step, 3 failed submits, at most 4 review rounds, one rerun of an unstable CI check, then find the cause. | The limits discussion |
| P11 | A job works in its own clone; origin is the fork; no worktrees. | `plan1.md` section 3 |
| P12 | Measure review counts and rounds first. | "most PRs get merged, so look at review counts and rounds" |
| P13 | Unchecked points go to `to-check.md`, problems to `bugs.md`; delete them when done. Each stage is tested, then a PR; the user merges. | Standing instruction |
| P14 | No cross review by another company's model. | "cross review seems unnecessary" |

Earlier decisions that P1 and P2 now overturn, listed so that the user can confirm the change:

- "Chief is fixed to Claude." Under P1 chief can be any tool's interactive session.
- "Role cards are built into Codex profiles from one source." Under P2 a session reads its card
  by path, so no converter is needed.
- "A Codex review runs read-only and chief writes its review file and `review.done`" (X4,
  decided 2026-12-21). Kept as an engine option, done by `jflow session` in place of chief.

## 3. The engine-free shape (proposals, 2026-12-22)

Three layers. Only the third differs per tool.

| Layer | What | Where |
|---|---|---|
| Contract | Steps, roles, what each role reads and writes, the ledger kinds and who may write each, the safety rules, the acceptance check | `harness/jflow/SPEC.md`, `harness/jflow/ledger-kinds.json` |
| Common base | The `jflow` command: ledger writes (`say`), ledger check (`check`), session control (`session`), the gates (`submit`, `check-exit`, `export`), clone, nodes, status | `harness/jflow/*.py` |
| Engine file | How one tool starts a session, resumes it, reads its session id, runs a read-only review; default models | `harness/jflow/engines/<engine>.json` |

Proposals made, each with the reason:

| # | Proposal | Why |
|---|---|---|
| D1 | Every ledger write goes through `jflow say <kind> key=value ...`, checked against `ledger-kinds.json` (fields and who may write the kind). `jflow check` checks a whole ledger. | P2. The old jflow's strongest part, without its size. Cards stop carrying JSON one-liners. |
| D2 | The writer is taken from `JFLOW_ROLE`, which `jflow session` sets for each session; `--by` cannot differ from it. | A role session can no longer write a chief line by mistake (the `by` gap found in review). It is not a security boundary: a session can still clear the variable. |
| D3 | Every engine runs one process per turn and resumes by session id (`claude -p --resume`, `codex exec resume`). An engine without resume gets a new session that reads the state of `out/`. | One model for every tool; no `claude --bg`, `claude agents` or `pgrep`. Also removes the 25–45 s wake (B4) and the trust dialog. |
| D4 | `jflow session start|wait|wake|stop|list|last` does the starting, waiting, waking and stopping from the engine file. Chief calls these and never a tool's own command. | P1, P4: the tool-specific part shrinks to one JSON file per tool. |
| D5 | Role cards are given by path in the first message ("read <card>"), not installed as tool agents. | Any tool that takes a prompt can run a role. |
| D6 | A review that cannot write (an engine with a read-only mode) answers with its review and a last line `jflow-review: {...}`; `jflow session wait` writes the file and the `review.done` line. Any review: `jflow say review.done` refuses when `repo/` has changes or another HEAD. | Keeps X4 for engines that have it, and checks "review never edits" for every engine. |
| D7 | Hooks get a plain entry: `guard_*.py --command <cmd> [--cwd <dir>]`, exit 2 with the reason. How to attach them to a tool is in `SPEC.md`. | P3. |
| D8 | `build_codex_agents.py`, the Codex and Claude session sections of the chief card, and the `.claude/settings.json` that `jflow clone` wrote are removed. | P4. |
| D9 | An acceptance test runs a whole job with a fake engine (a script that plays each role) through `jflow session`; `jflow check` passes on its ledger. A new engine is accepted when the same practice job passes `jflow check` with it. | Checks a tool's setup by running it, not by reading it. |

## 4. What was built, and what is checked (2026-12-22)

| Part | Size | Checked by |
|---|---|---|
| `jflow_ledger.py` (`say`, `check`), `ledger-kinds.json` with field types | 188 lines | `tests/jflow/test_ledger.py` |
| `jflow_session.py` (start, wait, wake, stop, list, last; a lock per chief home; read-only review collection) | 450 lines | `tests/jflow/test_session.py`, with a fake tool |
| `engines/claude.json`, `engines/codex.json` | 2 files | dry-run command lines in the tests; never run for real with `jflow session` |
| `SPEC.md` (the contract) | 1 file | `tests/jflow/test_acceptance.py`: a fake tool that knows only the contract runs a whole code job (plan, plan review, test and work at once, work review); every receipt is there and `jflow check` finds no problem |
| Plain hook entry `--command` | in `hook_common.py` | `tests/hooks/test_plain_entry.py` |
| Cards: every ledger write is `jflow say`; chief runs sessions only through `jflow session` | 5 role cards, 1 flow card | `tests/jflow/test_cards.py` |

`jflow.py` stays at 499 lines; the new code is in helper files. `build_codex_agents.py` and its
test are gone.

Two fresh-session reviews (Fable) were run; their High findings were fixed with a test each:
a stop that left a tool alive when it ignored SIGTERM, a read-only review woken in writable mode,
two starts racing for one name or slot, `wake --dry-run` that started a session, a round counted
again from 1 that told the new session to go on from the old one and overwrote the earlier
review, and job flags (`skip`, `nodes`, `sudo`, `plan_only`) accepted as text.

Not checked (in `to-check.md`): a real run with either engine (J1, X8 to X10), chief in a tool
other than Claude Code (J2), the PATH wrappers for a tool without hooks (J4). The Codex engine
cannot reach the `file` and `vault` exits from its sandbox; that is written in its engine file.
