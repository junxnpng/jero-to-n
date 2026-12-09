---
name: jverify-acceptance
description: Checks the acceptance file of a committed change - the one .jverify/acceptance/<id>.toml it adds is valid, its acceptance tests match the lock the test side wrote, no acceptance file of the base is touched, and no commit mixes acceptance files with implementation. Also has a separate test-writer subagent write and lock the acceptance tests. Reads git only. Use when a change has acceptance criteria, before implementing them (to write and lock the tests), or after (to check them), or through jverify-run.
---

# jverify-acceptance

Acceptance criteria say what a change must do. The tests that check them are written by a
test side that never reads the implementation, and locked; the implementer may only read
them. This skill writes and locks those tests (with a subagent) and checks the lock.
Needs Python 3.11 or newer (the scripts rerun under one on PATH if `python3` is older).

## 1. Write the acceptance file (a person, or the planning agent with one)

`.jverify/acceptance/<id>.toml`, the file name is the id; commit it alone or leave it to
the test side. One acceptance file per change: a change stacked on another uses that
branch as `--base`.

```toml
schema = 1
[change]
id = "AUTH-142"            # task = "AUTH-142" optional: the work item it belongs to
title = "Reject a session token at the exact expiry instant"
type = "bugfix"            # bugfix | feature | refactor | port
[scope]
paths = ["internal/auth/**"]
[interfaces]               # all the test side may read of the implementation
public = ["internal/auth: func Validate(tok Token, now time.Time) error"]
[tests]
acceptance = ["internal/auth/token_acceptance_test.go"]
[[items]]
n = 1
criterion = "Validate returns ErrExpired when now is equal to or later than ExpiresAt."
kind = "behaviour"         # behaviour | property | human (needs a reason = "...")
checks = []                # the test side fills in [{ test = "internal/auth:TestX" }]
```

A check is one of `test` (`<package folder>:<Test>`), `cmd` (with `expect_exit`), `suite`
or `differential`. A change that must rewrite or delete existing tests lists them under
`[[replaces]]` (`file`, optional `test`, `action` rewrite or delete, `reason`); only the
test side changes them, in its own commit. `[[objections]]` (`item`, `by` test-side or
human, `decision`, `date`) records how a dispute over an item was decided.

## 2. Write and lock the tests (before the implementation)

Start one general-purpose subagent, not in the background, with exactly this prompt:
`Read the file ~/.claude/skills/jverify-acceptance/writer.md from its first line to its
last and follow it.`, then `acceptance: <file>` and `repository: <repo>`. Pass nothing
about the implementation. It writes the tests, commits them alone and runs `lock.py`.
You (the implementer) never run `lock.py`, never edit those files, and never lock again.

## 3. Check (after the implementation is committed)

```bash
python3 ~/.claude/skills/jverify-acceptance/scripts/acceptance.py [--base origin/main]
```

| exit | meaning |
|---|---|
| 0 | pass |
| 1 | fail: a check below failed |
| 2 | unknown: no lock, two acceptance files, or one that is not valid |
| 3 | usage or git error, or an internal error |

The result is `.git/jverify/<head>/jverify-acceptance/result.json`. Locks are in
`.git/jverify/locks/<id>.json`, outside the work tree; a lock keeps every entry.

## Checks

| id | status |
|---|---|
| `A-0` | person: the change adds no acceptance file; unknown: it adds two or more, or one that is not valid |
| `I-7` | fail: an acceptance file of the base modified or deleted; the head's acceptance file, acceptance tests or `[[replaces]]` files differ from the lock, or its lock cannot be read; a locked acceptance file (found by id or a branch at head) left out of the change. unknown: an acceptance file with no lock, or another lock that cannot be read |
| `H-1` | fail: a commit (merges aside) that touches acceptance-kind files also touches other files than those of `[[replaces]]` |

To person (`needs_person`): no acceptance file, and each `[[replaces]]` entry.

## When it fails

- **I-7 differs:** the implementation must meet the locked tests as they are. Restore the
  files (`git checkout <lock commit> -- <file>`) in a new commit. If a test is wrong, do
  not fix it: say which item and why, for the test side or a person to decide; they fix
  and lock again, and record it under `[[objections]]`.
- **H-1:** split the commit: acceptance files alone, then the implementation.
- **No lock:** have the test side run step 2. Never lock your own change.
- **Left out:** restore the acceptance commit. If that change was dropped for good, a
  person (never the implementer) removes its `.git/jverify/locks/<id>.json`.

## Report

Name the acceptance file and its lock state (`matched`, `differs`, `absent`), each failed
check with its evidence, and list `needs_person` under "Needs a person".

## Limits

- **Who ran it:** the scripts cannot tell who wrote or locked the files; the split rests
  on step 2 being followed. A renamed branch with no task id escapes the left-out check.
- **Not here yet:** whether each item's tests pass and fail on the base (item states) is
  the next step of this skill (V7b).
