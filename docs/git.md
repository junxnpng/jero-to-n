---
name: git
description: How a job uses branches, commits and pull requests, from the start to the merge. Read it before changing a git repository
status: agreed
---

# Git and pull requests

[한국어](git.ko.md)

How a job that changes a repository gets from its base branch to a merged PR.

**One job = one branch = one commit = one PR.** For a direct push, see section 3.

## 1. Before the start

- Plan a request that looks like several commits as several PRs from the start. Each is a job of its own, with its own done
  criteria, review and log lines, and can be merged alone. One that needs another starts after the other is merged.
- Fetch, then branch from the newest base: `origin/<base>`, or the original repository's (usually `upstream/<base>`) when
  `origin` is a fork.
- **For a PR or a direct push,** use a separate branch and working copy, never a copy where the user has uncommitted changes.
- **For a file or an answer,** change the copy the user pointed to, leave their uncommitted changes alone, and do not commit.
  If the user ordered only a commit, commit just the job's changes on the branch checked out there.
- Name the branch after the job, such as `1228-login-bug`, so that the log, the job's folder and the branch lead to each other.
  Where the repository has its own way, keep it and put the job's name in: `fix/1228-login-bug`. If that does not fit, follow
  the repository; the `branch` field of the [history](history.md) log then makes the link.

## 2. The commit

- Exactly one commit on top of the base. Amend later fixes into it.
- Stage files by name, never everything at once. Look at the staged change for secrets, leftovers and files nobody asked for.
- The message is in English, in the style of the repository: what changed and why.

## 3. The push

- Before a push, a fork or a PR, look at the real address of the remote, not its name, and check in the table in section 3 of
  [compartments](compartments.md) whether it may go there. If the table says no, do not do it, even if this document allows
  it; ask the user.
- The first push is the commit that passed the review, unchanged. If it was changed after that, it is reviewed again. When a
  low-risk job skipped the review ([verification](verification.md) section 4), push the commit that passed the checks, such as
  the tests, unchanged. Later pushes follow section 5.
- Push only the job's own branch: to the user's fork if there is one, otherwise to `origin`. Never push directly to a fork's
  original (usually `upstream`); only open a PR there.
- When the job's branch may not be pushed to `origin` and the user has no fork, make one under the user's account. The order
  for a PR there covers that; without such an order, ask.
- After an amend or a rebase, use `--force-with-lease`, on the job's own branch only.

**When the user ordered a direct push to the base branch:**

- Make one commit on the newest base in the job's own branch, then push it to the base branch of the repository the user
  named. Without a name that is `origin`, but if `origin` is a fork, ask which one is meant. With this order, the original is
  allowed.
- Never force. If the push is refused because the base moved, fetch, rebase, rerun the checks and push again. If conflicts
  were resolved by hand, a new agent reviews first.
- The job is finished when the push is in. Clean up as in section 6.

## 4. Opening the PR

Open it without asking. Only when the user said not to, or chose another exit, leave it out and say that no PR was opened.

- **Where to:** with a fork, from the fork's branch to the base branch of the original repository (usually `upstream`).
  Without a fork, to the base branch of `origin`.
- **Title:** what changes, in one line, in the style of the repository.
- **Body:** what and why, how it was tested with results, what was not checked, what to look at first. Use the repository's
  template.
- In English, unless the repository uses another language.
- Leave out what only the user needs: local paths, machine names, the log, talk between agents.

## 5. After the PR is open

Do this without asking again.

| Event | What to do |
|---|---|
| CI fails | Fix, verify, and push after the review passed. After two failed fixes, stop and tell the user |
| Review comment | Only from people with write access: fix it if right, reply with evidence if wrong. Ask the user if it would change the done criteria |
| Conflict with the base | Rebase and rerun the checks. If conflicts were resolved by hand, a new agent reviews again |
| Closed without a merge | Ask the user what to do with the job |
| No change for 7 days | Stop and tell the user |

- After any change to the code, however small, a new agent reviews before the push. Only a job that skipped the review as low
  risk reruns its checks instead, as long as the change leaves the risk low.
- A comment posted from the user's account ends with a line that says an agent wrote it.

## 6. The end

- The user merges. Only then is a job with a PR finished.
- After that, remove the job's working copy and local branch if nothing in them is uncommitted. Leave the remote branch to the
  user.

## Limits

- A repository's own rules for contributions come first. Tell the user where they differ from this.
- Nothing wakes a session after the PR is open, unless another agent watches the PR. Section 5 then applies when the user
  opens the session again.
