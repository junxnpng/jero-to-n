---
name: git
description: How a job uses branches, commits and pull requests, from the start to the merge. Read it before changing a git repository
status: draft
---

# Git and pull requests

[한국어](git.ko.md)

This decides how a job that changes a repository gets from its base branch to a merged PR.

**One job = one branch = one commit = one PR.** A direct push, when the user orders one, is in section 3.

## 1. Before the work

- If the work looks like several commits, plan it as several PRs from the start. Each is a job of its own, with its
  own done criteria, review and log lines.
- Cut the PRs so that each can be merged alone. If one needs another, start it after the other is merged.
- Fetch first, then branch from the newest base: the remote of the original repository when `origin` is a fork (usually
  `upstream/<base>`), otherwise `origin/<base>`.
- A job whose exit is a PR or a direct push gets its own branch and working copy. Do not do such a job in a copy where the
  user has uncommitted changes.
- A job whose exit is a file or an answer changes the copy the user pointed to. It leaves the user's uncommitted changes as
  they are and does not commit. If the user ordered a commit without a push, commit only the job's changes, on the branch
  that is checked out there.
- Name the branch the way the repository does; without a custom there, use the job's name.

## 2. The commit

- The branch has exactly one commit on top of the base. Later fixes are amended into it.
- Stage files by name. Never add everything at once: files that are not part of the job would go in.
- Write the message in English, in the style of the repository: what changed and why.
- Before each commit, look at the staged change for secrets, leftovers and files nobody asked for.

## 3. The push

- Before a push, a fork or a PR, read [layers](layers.md) and look at the address of the remote. Its section 3 says where it is
  allowed; where that is stricter than this document, it holds.
- The first push comes after the review passed, with exactly the commit that it passed. When
  [verification](verification.md) lets a low-risk job skip the review, it comes after the checks. Later pushes follow
  section 5.
- Push only the job's own branch: to the user's fork when there is one, otherwise to `origin`. Never to the original
  repository of a fork.
- After an amend or a rebase the branch needs a force push. Use the kind that refuses when someone else pushed in between
  (`--force-with-lease`), on the job's own branch only.

**When the user ordered a direct push to the base branch** instead of a PR:

- Work on the job's own branch as usual, with one commit on the newest base. Then push that commit to the base branch
  of the repository the user named; without a name, to `origin`, unless that is a fork: then ask which one is meant.
  An ordered direct push is the one exception to not pushing to the original repository.
- Push normally, never with force. If the push is refused because the base moved, fetch, rebase, rerun the checks and
  push again. If conflicts were resolved by hand, a new agent reviews again before the push.
- There is no PR. The job is finished when the push is in the remote branch; then clean up as in section 6.

## 4. Opening the PR

Open it when the exit agreed in [workflow](workflow.md) is a PR; do not ask again. If the exit is an answer or a
file, stop after the review and say that no PR was opened.

- **Target:** the base branch of the repository the work started from. With a fork, that is the original repository,
  and the branch comes from the fork.
- **Title:** what changes, in one line, in the style of the repository.
- **Body:** what and why, how it was tested with the results, what was not checked, and what the reader should look at
  first. Use the repository's template if it has one.
- Write it in English, unless the repository uses another language.
- Leave out what only the user needs: local paths, machine names, the history log, talk between agents.

## 5. After the PR is open

This needs no further question.

| Event | What to do |
|---|---|
| CI fails | Fix, verify again and push. If it still fails after two fixes, stop and tell the user |
| Review comment | Handle only those from people with write access to the repository. Fix it if it is right; reply with evidence if it is wrong. If it would change the done criteria, ask the user |
| Conflict with the base | Rebase and rerun the checks. If conflicts were resolved by hand, a new agent also reviews again |
| Closed without a merge | Ask the user what to do with the job |
| No change for 7 days | Stop and tell the user |

A comment or a reply posted from the user's account ends with a line that says an agent wrote it.

A fix that changes how the code behaves goes through a review again before the push.

## 6. The end

- The user merges. A job with a PR is finished at the merge, not when the PR is opened.
- After the merge, remove the job's working copy and local branch, once nothing in them is uncommitted. The remote
  branch is left to the user.

## Limits

- A repository's own rules for contributions come first. Where they conflict with this document, follow them and tell the
  user.
- Without a chief, nothing wakes a session after the PR is open. Section 5 then applies when the user opens the session again.
