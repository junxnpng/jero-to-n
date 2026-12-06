---
name: jreview-find
description: Lists suspected behaviour and security defects that the current branch adds against a base branch, as unverified candidates in candidates.json of a jreview run folder. Use when asked to find defects in a branch or diff with jreview, or as the first stage of a jreview review.
---

# jreview-find

Run the steps in order. One subagent reads the code; you do not review code yourself. Write
files only in the run folder; never edit the code under review. Report; never block.
`<skill>` is the folder of this file; read nothing else outside the run folder and `<repo>`.

## 1. Arguments

- base branch: the first word that is not an option (default `main`);
- `--run <folder>`: add to that run folder instead of making a new one.

## 2. Fix the change (writes nothing; every stop here leaves no file)

1. `<repo>` = `git rev-parse --show-toplevel`; run every command from `<repo>`.
2. With `--run`: the folder must hold `packet/meta.txt`; take `<base>`, `<mb>`, `<head>` from
   it (lines `base: `, `merge base: `, `head: `). If `git rev-parse HEAD` differs from
   `<head>`, say so: the run reviews `<head>`, not the checkout.
3. Without `--run`: `<mb>` = `git merge-base <base> HEAD` (none: say so, stop); `<head>` =
   `git rev-parse HEAD`. From here on use `<head>`, never `HEAD`.
4. `git diff --quiet <mb> <head>` exits 0: say "nothing to review" and stop.

## 3. Run folder and packet

1. Without `--run`: add the line `.jreview/` to the file `git rev-parse --git-path
   info/exclude` names, if missing. `<run>` = `<repo>/.jreview/<UTC date -u
   +%Y%m%dT%H%M%SZ>-<short head>/`; make `<run>/packet/` and `<run>/candidates/`; write
   `packet/meta.txt` with the three lines `base: <base>`, `merge base: <mb>`, `head: <head>`.
2. Write `packet/diff.patch` = `git diff <mb> <head>` (if missing).
3. `packet/rules.md` (if missing) = `git show <base>:REVIEW.md`; when that fails, the text of
   "Default rules" below. Never the working tree's `REVIEW.md`.
4. Never put commit messages, `git log` output or agent reports anywhere in the packet.

## 4. Find

1. `git worktree add --detach <repo>/.jreview/worktrees/<run name>-find <head>`.
2. Start one general-purpose subagent (no model or effort given: it runs on the session's).
   Prompt: the text of `<skill>/find.md`, then `repository: <worktree>`, then `diff:` and the
   contents of `packet/diff.patch`, then `rules:` and the contents of `packet/rules.md`.
   Nothing else: no commit messages, no paths under `.jreview/` other than the worktree.
3. Save its raw reply in `<run>/candidates/find.txt`. Then, in every case,
   `git worktree remove --force <worktree>` and `git worktree prune`.
4. The subagent failed, or its reply has no JSON list block that parses, or a row lacks
   `path`, `line` or `claim`: find failed. Change nothing in `candidates.json`; go to step 6.

## 5. Append to `candidates.json`

`<run>/candidates.json` is a JSON list (start with `[]` when missing). Append one row per
reply row, ids going on from the highest `C<n>` already there:

`{"candidate": "C<n>", "source": "find", "path": ..., "line": ..., "order_severity": ...,
"claim": ..., "evidence": ..., "outcome": null}`

`order_severity` is the row's `severity` when it is `high`, `medium` or `low`, else `medium`.
It only orders candidates; the verifier decides the final severity. Keep every existing row
as it is.

## 6. Status and message

Write `<run>/find-status.txt`, one line: `find: ok, <N> candidates` or
`find: failed: <reason>`. Then print that line, the run folder path, and the new candidates
as a list, one per line: `<id> <order_severity> <path>:<line> <claim>`, or "no candidates".
Say that they are unverified; `/jreview-verify --run <run>` checks them once it exists.

## Default rules

Used as `packet/rules.md` when the base branch has no `REVIEW.md`:

```
Look for behaviour and security defects that this change adds: wrong results on a reachable
path, crashes, lost or corrupted data, broken error handling, races, injection, missing
authorization or validation, secrets leaked by run-time behaviour (logs, responses, errors).

Do not report: style and lint items (formatting, naming, comments, docstring wording, type
hints, imports); test strength (missing tests, weak assertions, coverage); problems that
existed before the change (a defect counts only if the change adds it or makes it
reachable); secrets committed as literals in the diff.

Never run build, lint or tests to look for defects.
```
