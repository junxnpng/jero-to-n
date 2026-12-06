# Implementation notes: step 5b, the grade (risk tier)

Branch `jreview-skills-5b`, stacked on `jreview-skills-trim` (PR #15). Decision of the user:
no tier rule of jreview's own; use jverify's `jverify-grade` skill.

## Built

- `skills/jreview/SKILL.md` (43 -> 52 lines): after find (step 3), when the run folder exists
  and find is ok, `jreview` calls the Skill tool with skill `jverify-grade` and args `--base
  <merge base> --head <head>` from `<run>/packet/meta.txt`, and runs only its `grade.py` from
  the folder the Skill tool names for it, none of the skills it recommends. `<grade>` is
  `<grade> (<why of checks in result.json>)` on exit 0, else `not graded (<reason>)`:
  `jverify-grade not installed`, `empty change` (exit 2) or its error line (exit 3, such as
  Python older than 3.11). The grade never stops the review. Verify gets `--grade <grade>` as
  the last argument; the final message shows the grade (from `report.md`, or by itself when
  `report.md` has no `grade:` line, e.g. verify stopped early).
- `skills/jreview-verify/SKILL.md` (129 -> 130 lines): `--grade <text>` (the rest of the
  arguments), written as `grade: <text>` after `base:` in `report.md`. Without `--grade` no
  grade line (verify called by hand).
- Who writes: `jreview` still writes no file; `grade.py` writes its own `result.json` under
  `.git/jverify/<head>/jverify-grade/`; verify writes the line into `report.md`. This keeps the
  one writer of `report.md`.
- How jreview reaches jverify-grade: by name through the Skill tool, as it reaches
  `jreview-find`. No path outside its own folder, the run folder and the repo is named in
  jreview's skill files; the script path comes from the Skill tool's base directory of
  `jverify-grade`.
- Nothing uses the grade yet; 5a-1 will call the extra reviewers on yellow and red.
- `tests/run.sh`: `skill_src` maps `jverify-*` to `../jverify/skills/`; `run_jreview` links
  `jverify-grade` too; `check_verify` (all `/jreview` modes) drops the `jverify-grade` call
  from the order check, requires exactly one such call when it is linked, `--grade` in the
  verify args, one `grade: (green|yellow|red|not graded) (...)` line in `report.md` (green or
  not graded on `bug` and `clean`) and a `grade:` line in the last message.
- README (new "Grade (risk tier)" section, table row, tests line) and `plan-skills.md` step 5.
- No new script, so no new unit tests.

## Tests

| Command | Result | Cost | Denials |
|---|---|---|---|
| `tests/run.sh unit` | exit 0: shellcheck 0 findings; install 84 passed; python 247 passed | - | - |
| `JREVIEW_PROJECT_ONLY=1 tests/run.sh jreview`, `tests/runs/jreview/20261206T124711Z/` | exit 0, every check PASS. `bug`: F1 high `mathlib/stats.py:16`, `complete`, `grade: not graded (needs Python 3.11 or newer)`; `clean`: 0 candidates, `none`, `complete`, `grade: not graded (jverify-grade: needs Python 3.11 or newer)` | $0.36 + $0.24 = $0.61 | 0, 1 |

- Both runs called `jverify-grade` once and ran `python3 <scratch>/.claude/skills/jverify-grade/scripts/grade.py
  --base <full merge base> --head <full head>` (this worktree's copy, through the link). The
  scratch session's `python3` is 3.9.6, so `grade.py` exited 3 and the review went on with
  `not graded`, as intended. The session did not try `python3.12`. A real green/yellow/red
  grade was therefore not seen end to end.
- The one denial (clean) is `cd <repo> && git worktree remove --force ... && git worktree
  prune` in find's step 3.3: a chained command against find's own rule, not part of this
  change; the worktree was still removed (the worktree check passed).
- In the bug run the Skill args carried a short merge base (`--base ac12487`); the command it
  ran used the full SHA from `meta.txt`.
- My own probe of `grade.py` on the scratch branches (a command that started with `rm -rf` of
  a scratchpad folder) was permission-denied; not retried. bug and clean were reasoned green
  from the rules (7 changed lines, one file, no test, no sensitive path or content).

## Open items

- The worktree's `jverify/skills/jverify-grade/scripts/grade.py` exits 3 on Python < 3.11. The
  copy installed in `~/.claude/skills/jverify-grade` comes from another checkout
  (`/Users/jun/Documents/jverify-impl`, commit e23b4f1 "Rerun jverify-intake and jverify-grade
  under a newer Python when python3 is too old", not on main) and reruns itself under
  `python3.12`. Once that is merged, `/jreview` on this Mac gets a real grade.
- The `yellow` and `red` scratch branches were not run (each is a full review run); a grade
  other than `not graded` is untested end to end.
- Without `JREVIEW_PROJECT_ONLY=1`, `tests/run.sh jreview` stops at setup on this Mac, since
  `~/.claude/skills/jverify-grade` is a plain copy, not a link to this checkout (by design).
- The reason text of `not graded` varies a little between runs (with or without the
  `jverify-grade:` prefix); the tests accept any text in parentheses.

## Deviations

- The grade is taken after find, not before or alongside it: the run's merge base and head
  are fixed by find's `start_run.py`, and `grade.py` should see the same fixed SHAs.
- `--head <head>` is passed besides `--base`, so the grade is of the reviewed head even if
  `HEAD` moves.
- The `grade:` line is written by verify from `--grade`, not by `jreview` into the run folder,
  so `jreview` keeps writing no file.
