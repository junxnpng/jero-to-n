---
name: jreview-find
description: Lists suspected behaviour and security defects that the current branch adds against a base branch, as unverified candidates in candidates.json of a jreview run folder. Use when asked to find defects in a branch or diff with jreview, or as the first stage of a jreview review.
---

# jreview-find

Run the steps in order. One subagent reads the code; you do not review code yourself. Write
only in the run folder, `.jreview/worktrees/` and `info/exclude`; never edit the code under
review. Report; never block. `<skill>` is the folder of this file; read nothing else outside
the run folder, `<repo>` and the `--settings` file. Run each shell command alone, without `;`,
`&&`, `$(...)` or here-documents: take the time from one plain `date -u +%Y%m%dT%H%M%SZ` call.

## 1. Arguments

- base branch: the first word that is neither an option nor an option's value (default `main`);
- `--run <folder>`: add to that run folder instead of making a new one;
- `--settings <file>`: `<set>` = the output of `python3 <skill>/bin/read_settings.py <file>
  find`; it exits non-zero: print its output and stop (nothing written). No `--settings`:
  `<set>` = `find: model session, effort session`;
- `--deadline <unix seconds>` (set by `jreview`): start no subagent after it.

## 2. Fix the change (writes nothing; a stop here leaves no file, except as said in 2.5)

1. `<repo>` = `git rev-parse --show-toplevel`; run every command from `<repo>`.
2. With `--run`: the folder must hold `packet/meta.txt` (else say so and stop); take `<base>`,
   `<mb>`, `<head>` from its lines `base: `, `merge base: `, `head: `. If `git rev-parse HEAD`
   differs from `<head>`, say so: the run reviews `<head>`, not the checkout.
3. Without `--run`: `<mb>` = `git merge-base <base> HEAD` (none: say so, stop); `<head>` =
   `git rev-parse HEAD`. From here on use `<head>`, never `HEAD`.
4. `git status --porcelain -- . ':!.jreview'` not empty: say "uncommitted changes are not
   reviewed (only commits up to <short head>)" in the final message.
5. `git diff --quiet <mb> <head>` exits 0: say "nothing to review: no committed change" and
   stop; with `--run`, first write `<run>/find-status.txt` as `find: skipped: empty diff`.

## 3. Run folder and packet

1. Without `--run`: add the line `.jreview/` to the file `git rev-parse --git-path
   info/exclude` names, if missing. `<run>` = `<repo>/.jreview/<UTC date -u
   +%Y%m%dT%H%M%SZ>-<short head>/`; make `<run>/packet/` and `<run>/candidates/`; write
   `packet/meta.txt` with the three lines `base: <base>`, `merge base: <mb>`, `head: <head>`.
2. If missing: `packet/diff.patch` = `git diff <mb> <head>`; `packet/rules.md` =
   `git show <base>:REVIEW.md`, or when that fails the "Default rules" below (never the
   working tree's `REVIEW.md`). No commit messages, `git log` output or agent reports.
3. Run `python3 <skill>/bin/read_settings.py --record <run> <the --settings file, or -> find`
   (it writes the `find:` line of `packet/settings.txt`); never edit that file yourself. Non-zero
   exit: find failed: its output; go to step 6.

## 4. Find

1. `--deadline` given and `date +%s` past it: find failed: `time limit`; go to step 6.
   `git worktree add --detach <repo>/.jreview/worktrees/<run name>-find <head>` (fails: 4.4).
2. Start one general-purpose subagent with `model` and `effort` as in `<set>` (leave out a
   value that is `session` or `default`); not in the background: wait for its reply.
   Its prompt is exactly this, with the three values filled in and nothing added:
   `Read the file <skill>/find.md from its first line to its last and follow it.`, then
   `repository: <worktree>`, then `rules:` and the contents of `packet/rules.md` in a fenced
   block, then `diff:` and the contents of `packet/diff.patch` in a fenced block. Do not copy,
   shorten or retell `find.md` yourself: the subagent reads it.
3. Write its reply to `<run>/candidates/find.txt` word for word. Then, in every case,
   `git worktree remove --force <worktree>` and `git worktree prune`.
4. The subagent failed, or its reply has no JSON list block that parses, or a row lacks
   `path`, `line` or `claim`, or its last line is not `role-read: find`: find failed. Change nothing in `candidates.json`; go to step 6.

## 5. Append to `candidates.json`

`<run>/candidates.json` is a JSON list (start with `[]` when missing). Append one row per
reply row, ids going on from the highest `C<n>` already there:

`{"candidate": "C<n>", "source": "find", "path": ..., "line": ..., "order_severity": ...,
"claim": ..., "evidence": ..., "outcome": null}`

`order_severity` = the row's `severity` if `high`, `medium` or `low`, else `medium` (it only
orders candidates; the verifier decides). Keep existing rows as they are.

## 6. Status and message

Write `<run>/find-status.txt`, one line: `find: ok, <N> candidates` or
`find: failed: <reason>`. Then print that line, the run folder path, the uncommitted-changes
note of 2.4 if any, and the new candidates, one per line:
`<id> <order_severity> <path>:<line> <claim>`, or "no candidates". Say that they are
unverified; `/jreview-verify --run <run>` checks them.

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
