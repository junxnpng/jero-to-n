# Implementation notes: plan-skills.md, pull request 1 (steps 0 and 1)

Date: 2026-12-06. Branch `jreview-skills-1` from `origin/main`.

## What was built

Step 0:

- `v1/`: `SKILL.md`, `roles/`, `references/`, `templates/`, `settings.yaml` moved with `git mv`
  (history kept). `bin/check_findings.py`, `tests/` and its fixtures stay where they were.
- `install.sh` rewritten: `install.sh [--dry-run | --apply | --check | --remove]
  [--skills-dir DIR] SKILL...` and `install.sh --list [--skills-dir DIR]`. No name is a usage
  error (exit 2). Each skill is one folder link `DIR/<name> -> <jreview>/skills/<name>`. A link
  whose target is inside `skills/` is the script's own (a wrong own link is relinked); anything
  else at a named path (folder, file, link elsewhere) stops the whole run before any change.
  Names are checked first (`[a-z0-9-]`, `skills/<name>/SKILL.md` must exist except for
  `--remove`, no name twice). `--remove` removes only named own links, also of a skill no
  longer in `skills/`. The skills folder must be absolute, exist, not be a link, not be `/`,
  `$HOME` or inside `skills/`. bash 3.2; only `readlink` without flags, `ln -s`, `rm`.
- `tests/test_install.sh` rewritten: a copy of `install.sh` runs beside two made-up skills in a
  `mktemp -d` folder; the last test runs the real script's `--list` into a temporary folder.
- `tests/run.sh [unit | find]`: `unit` (default) runs shellcheck when installed, the install
  tests, and the checker tests with `python3 -m pytest -q -p no:cacheprovider` (or says
  skipped when pytest is missing). `find` is the behaviour run below.
- README: a section on the small skills and how to install them, and a note that `v1/` is
  source material; the v1 sections are marked as v1.
- `.gitignore`: `/jun-harness/jreview/tests/runs/`.

Step 1:

- `skills/jreview-find/SKILL.md` (84 lines including 4 lines of front matter) and
  `skills/jreview-find/find.md` (the role, 64 lines). Arguments: base branch (default `main`),
  `--run <folder>`. Fixes merge base and head, makes the run folder
  `<repo>/.jreview/<UTC time>-<short head>/` (adds `.jreview/` to `info/exclude`), writes
  `packet/meta.txt`, `packet/diff.patch`, `packet/rules.md` (`git show <base>:REVIEW.md`, else
  the default rules written at the end of the skill), runs one general-purpose subagent with
  `find.md`, the worktree path, the diff and the rules, saves the raw reply in
  `candidates/find.txt`, appends rows to `candidates.json`, writes `find-status.txt` and prints
  the list. The skill reads only `find.md` in its own folder, the run folder and the repository.

## Commands and results

`tests/run.sh unit` (exit 0):

```
shellcheck: 0 findings            (install.sh tests/run.sh tests/test_install.sh tests/make_scratch.sh)
66 passed, 0 failed               (install tests)
112 passed in 1.91s               (checker tests, pytest 8.4.2, Python 3.9)
```

`tests/run.sh` with no argument runs `unit` (exit 0); an unknown kind exits 2.

`tests/run.sh find` (exit 0), first round, no change to the skill text was needed. Logs and run
folders: `tests/runs/find/20261206T074250Z/` (ignored by git; `bug.jsonl`, `clean.jsonl` are
the stream-json session logs, `*.result.txt` the final messages, `*-run/` the run folders).
Command per branch, from the scratch repository with `.claude/skills/jreview-find` linked:

```
timeout 1200 claude -p "/jreview-find main" --model sonnet --output-format stream-json --verbose \
  --max-budget-usd 5 --allowedTools Skill Agent Read Grep Glob Write Edit \
  "Bash(git *)" "Bash(mkdir *)" "Bash(date *)" "Bash(ls *)" "Bash(cat *)"
```

| Branch | Result | candidates.json | Cost |
|---|---|---|---|
| `bug` | `find: ok, 1 candidates`; PASS | `C1 high mathlib/stats.py:16` "median returns the upper middle element for even-length input instead of the average of the two middle elements" (evidence: `[1, 2, 3, 4]` gives 3, not 2.5) | $0.20 |
| `clean` | `find: ok, 0 candidates`; PASS | `[]` (`no finding worth fixing`) | $0.16 |

Seen in the session logs: no permission denials; the worktree `<run name>-find` was added and
removed in both runs (`git worktree list` afterwards: only the main checkout); `packet/rules.md`
is the base branch's `REVIEW.md`; `packet/meta.txt` has base, merge base and head.

## Departures from the plan, and why

- `candidates.json` rows carry `evidence` and `outcome: null` besides the six fields the plan
  lists: evidence stays with the claim for the report, and `null` marks "not verified yet".
  Verify must not give `evidence` to its verifiers (v1 rule).
- Two files the plan does not name: `packet/meta.txt` (base, merge base, head) so a later skill
  given `--run` reviews the same fixed head, and `find-status.txt` (one line, `find: ok, N
  candidates` or `find: failed: <reason>`) as the "first line" that shows a failure.
- The find subagent gets no "tools you can use" line (no parts check until step 5); it is told
  to use plain search.
- `find.md` severity: `high` no longer includes "breaks the intent or an acceptance criterion"
  (intent is the intent skill's job).
- `tests/run.sh unit` also runs shellcheck on the four scripts when it is installed.
- `plan-skills.md` was untracked; it is committed on this branch (first commit).
- `SKILL.md` is 84 lines with the front matter (plan: at most about 80).
- `tests/make_scratch.sh` is unchanged; it looks for `settings.yaml` at the top level, now in
  `v1/`, so it no longer writes the v1 settings copies (it prints a note). Nothing new needs
  them.

## Not shown by the runs

- A base branch without `REVIEW.md` (default rules): the scratch `main` has one.
- `--run <folder>` (adding to an existing run folder), a failing subagent, a reply without a
  JSON block, an empty diff.
- In both runs the find subagent answered from the inline diff without reading any file (no
  tool calls); the diff is 8 lines. Whether it reads the code on a larger diff is not shown.
- The `claude -p` sessions still load the real user settings (`~/.claude` CLAUDE.md, plugins,
  skills); only the skill under test came through the scratch repository's link. The final
  messages were in Korean because of the global CLAUDE.md.
- `install.sh` was not run against the real `~/.claude/skills` (not allowed here); only on
  temporary folders.

## Left for pull request 2 (step 2)

- `skills/jreview-verify/` with `SKILL.md`, `verify.md` (v1 `roles/verify.md` without repro
  and merge-base parts) and `bin/`; move `bin/check_findings.py`, its tests and fixtures there
  and point `tests/run.sh unit` at the new place.
- `tests/run.sh verify`: find then verify on `bug` and `clean`, and a hand-written false claim
  in `candidates.json` that must end in `dropped.json`.
- Verify fills `outcome` and ignores `evidence` when it starts verifiers.
