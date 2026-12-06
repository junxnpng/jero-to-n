# Implementation notes: step 5a-2, Codex as a source and switching sources off

Branch `jreview-skills-5a2`, from `origin/main` (jreview up to 5a-1 merged).

## Built

- `skills/jreview-sources/bin/sources.py`: new mode `codex <run> [--deadline <unix s>]
  [--timeout <s>]` (runs Codex, writes the status line, adds the rows); `add` and `not-run`
  accept `codex`; `check` takes `--settings <file>` (its `sources:` section) and `--skip
  <name>[,<name>]`, prints and records `<name>: skipped (off)` for an off source, and refuses an
  unknown name before writing anything. `sources-status.txt` now has three lines, in the order
  code-review, security-review, codex. `JREVIEW_CODEX` names the codex command (tests).
- Codex parser: items `- [P<n>] <title> — <path>:<start>-<end>` under `Review comment:` /
  `Full review comments:`, body indented below; also a JSON object with a `findings` list
  (Codex's review output shape). `[P0]`/`[P1]` high, `[P2]` medium, `[P3]` low, none medium.
  Claim = `<title>: <first sentence of the body>`; evidence = the body (verify never passes it
  to a verifier). Absolute paths are made relative to the repository (realpath, so
  `/tmp` vs `/private/tmp` match). No heading and no item = 0 candidates; a heading or item line
  without a readable item = `not run: unparsable output (...)`. Codex marks nothing
  pre-existing, so nothing is dropped as such.
- `read_settings.py` (all four copies identical): optional top-level `sources:` as a flow
  mapping or a block (`code-review`, `security-review`, `codex`; `on`/`off`; missing = on),
  checked whatever stage is asked, so a bad name stops `jreview-find` before anything starts;
  `switches(text)` for `sources.py`. The copy test now compares all four copies (it compared
  three).
- `skills/jreview-sources/SKILL.md` (56 -> 62 lines): `--skip`; `check` gets `--settings` and
  `--skip`; codex is the third reviewer, one Bash call (timeout 400000 ms) of `sources.py codex
  <run> [--deadline <d>]`, no relay subagent.
- `skills/jreview/SKILL.md` (58 -> 60 lines): `--skip <names>` checked against the three
  names before find (else "unknown source <name>" and stop), passed to `jreview-sources` only.
- `tests/fake-codex/codex`: answers `login status` and `exec review` with `--json` events
  (modes by `FAKE_CODEX`: finding, none, fail, interrupted, garbage, sleep, logged-out),
  appends its arguments to `FAKE_CODEX_ARGS`; `--version` and the v1 `review` failure kept.
- `tests/test_sources.py` (24 -> 53 tests), `tests/test_read_settings.py` (+11 cases),
  `tests/run.sh sources` (see Tests), README, `plan-skills.md`.

## How Codex is invoked

`sources.py codex` runs, from `git rev-parse --show-toplevel`, stdin closed, in its own
process group:

```
codex exec review --base <merge base sha> -c sandbox_mode="read-only" -c approval_policy="never" --ephemeral --json
```

No prompt (Codex's own review prompt), no packet, candidates or secrets. Before it:
`HEAD` must be the run's head (Codex diffs the checked-out tree); `codex` on PATH (else `not
run: codex not installed (npm install -g @openai/codex, then codex login)`); `codex login
status` exit 0 (else `not run: not logged in (codex login)`); with `--deadline`, at least 60 s
left (else `not run: time limit`) and the limit becomes min(300 s, time left). Timeout: the
process group gets SIGTERM, then SIGKILL; `not run: timed out after <n> s`. The JSONL events
go to `candidates/codex-events.jsonl`, stderr to `candidates/codex-stderr.txt`, the last
`agent_message` to `candidates/codex.txt`. Non-zero exit: `not run: codex exited <n>: <the
last error message, JSON bodies unwrapped, 200 chars>`; no message: `no review in the output`;
"Review was interrupted": `review interrupted`.

Probes on this Mac (codex-cli 0.164.0, logged in with ChatGPT), on the scratch `red` branch:

1. As configured: exit 1 in 5 s, events `error` / `turn.failed`: "The 'gpt-6.1-sol' model is
   not supported when using Codex with a ChatGPT account." plus the agent message "Review was
   interrupted...". `read_events` turns this into `codex exited 1: The 'gpt-6.1-sol' model is
   not supported when using Codex with a ChatGPT account.`
2. With `-m gpt-6-luna` (a model in `~/.codex/models_cache.json`; only to learn the output) and
   `--base <merge base sha>` (the SHA form works): exit 0 in 26 s, one finding `- [P1] Require
   a complete signature before accepting a token — /private/tmp/.../mathlib/auth/token.py:20-20`
   (the planted defect); the sandbox held (Codex's own `git diff` could not even write git's
   cache file); `git status` clean after. The parser turns this reply into one high row on
   `mathlib/auth/token.py:20`.

## Switching sources off

Settings file: `sources: {code-review: on, security-review: off, codex: on}` (or a block).
Command line: `/jreview main --skip security-review` (or `--skip a,b`), also on
`/jreview-sources`. Either gives `<name>: skipped (off)` in `sources-status.txt` and the
`sources:` line of `report.md`; off wins over a `not run` reason. Unknown names: settings ->
every stage's `read_settings.py` refuses the file (find stops first); `--skip` -> `jreview`
stops before find, and `sources.py check` refuses before writing.

## Tests

| Command | Result | Cost | Denials |
|---|---|---|---|
| `tests/run.sh unit` | exit 0: shellcheck 0 findings; install 84 passed; python 311 passed | - | - |
| Codex probes 1 and 2 (real codex, above) | format and failure seen | Codex usage only (2 short calls) | - |
| `JREVIEW_PROJECT_ONLY=1 tests/run.sh sources`, `tests/runs/sources/20261206T131916Z/` | exit 0, every check PASS | $0.62 (37 turns) | 0 |

The behaviour run used the **fake** codex (`JREVIEW_CODEX=tests/fake-codex/codex`): the real
one fails on this account with the configured model (probe 1), so it would only show a `not
run` line. `/jreview main --skip security-review` on `red`: grade `red (sensitive.auth
(mathlib/auth/__init__.py); size yellow changed-lines)`; Skill calls find, jverify-grade,
jreview-sources `--run <folder> --deadline <d> --skip security-review`, verify `--run ...
--grade ...`. `sources-status.txt`: `code-review: ok, 1 candidate (0 pre-existing dropped)`,
`security-review: skipped (off)`, `codex: ok, 1 candidate`. The fake was called once as `exec
review --base <merge base> -c sandbox_mode="read-only" -c approval_policy="never" --ephemeral
--json`; no relay subagent for codex or security-review. Rows C2 (code-review, medium) and C3
(codex, high) well formed; all three candidates confirmed high (F1-F3, one defect at
`mathlib/auth/token.py:20`), checker `ok: 3 findings`, status `complete`, `report.md` sources
line matches, 3 verifiers, none got finder or source evidence. One run; no rerun needed.

## Limits

- The real Codex on this machine gives `not run` until the model in `~/.codex/config.toml` (or
  a `review_model`) is one the ChatGPT account may use; jreview passes no model (no setting for
  it was added). A real Codex review inside a `/jreview` run is therefore untested.
- Codex reviews `git diff <merge base>` of the working tree: uncommitted edits are seen too.
- It runs in sequence after the built-ins and may take up to 300 s of the 600 s run limit;
  verify then may hit the time limit sooner.
- The Codex call inherits the environment (needed for its own auth); jreview adds nothing to
  it. Codex reads the user's Codex config (hooks, MCP servers) as usual; `--ignore-user-config`
  was not used since it also drops the user's model choice.
- The read-only sandbox was seen working in probe 2 (it denied a write under `/tmp`); a Codex
  version that ignores `-c sandbox_mode` would not be caught by jreview.
- One defect still gives one finding per source (dedup merges only identical claims).

## Deviations

- Codex runs from `sources.py` (a Python subprocess with its own timeout) rather than a bare
  `codex` Bash call, so the timeout, process-group kill, error extraction and the status line
  are in tested code; the skill still makes one plain Bash call.
- `codex exec review` (with `--json`) instead of v1's `codex review`, for machine-readable
  events; the review itself is still a text message, parsed by `sources.py`.
- Source name `codex` (v1 used `codex-review`).
