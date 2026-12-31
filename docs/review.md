---
name: review
description: Who reviews a finished result, what the reviewer gets, does and answers, and what happens after a block. Read it when asking for a review and when you are the reviewer
status: agreed
covers:
  - scripts/check-json.sh
---

# How to review

[한국어](review.ko.md)

The agent that built the result does not review it. A new agent starts without the conversation, so it does not inherit the
worker's assumptions. Whether a job may skip the review is in section 4 of [verification](verification.md).

Look at the finished result once, properly. Do not review every intermediate step.

If you are the reviewer, sections 3 to 5 are your job.

## 1. Who reviews

- **A higher model than the worker's reviews, or at least one on the same level when no higher one can be used.** The order is
  in [personal/models.md](../personal/models.md).
- **If the tool cannot start a new agent,** prepare what the reviewer gets, and ask the chief to start it. Without a chief, ask
  the user to open a review session with it. Until then the review is "not checked".

## 2. What the reviewer gets

Whoever starts the reviewer writes a request and sends one line, nothing else:

```text
You are the reviewer. Read <path of this document> first and work as its sections 3 to 5 say. The request: <its path>
```

With a job's folder, the request is `out/review-<round>-request.json` in it. Otherwise it goes into a temporary folder. The last
three fields are only for the second round and later.

```json
{
  "round": 2,
  "request": "로그인이 풀리는 버그 고쳐줘",
  "done_criteria": ["Login works after the token expires"],
  "do_not": ["Change the login page"],
  "settled": [{"what": "Old tokens may stop working", "decided_in": "the user's message of 2026-12-28"}],
  "result": {"repository": "~/chief/jobs/1228-login-bug/repo", "from": "57d24ba", "commit": "de52dd7"},
  "already_run": [{"command": "go test ./auth", "commit": "de52dd7", "output": "ok  my-app/auth  0.41s"}],
  "checks": [{"command": "go test ./...", "expect": "exit code 0, no line with FAIL"}],
  "limits": ["No network"],
  "changed_since": "commit a1b2c3d",
  "earlier_findings": [
    {"level": "high", "where": "auth/session.go:42", "problem": "The new token is not saved",
     "evidence": "TestRenew fails when it runs twice", "fix": "Save it before the answer is sent"}
  ],
  "answers": [{"finding": 1, "answer": "fixed", "evidence": "auth/session.go:44"}]
}
```

| Field | What to write |
|---|---|
| `round` | Counts on through the whole job, also after a pass |
| `request`, `done_criteria`, `do_not` | The user's words, and the confirmed fields, copied |
| `settled` | Limits and trade-offs the user already decided, copied, each with where it was decided |
| `result` | `repository`, `from` (the commit it started from) and `commit` (the one to review, or the id of a staged tree); or `diff` or `files` with the paths |
| `already_run` | What was run at which commit, and its output or the path of the log |
| `checks` | Commands for the reviewer, and what they should print |
| `limits` | What this job adds to the limits in section 3 |
| `changed_since` | The commit reviewed last, or the path of a diff since then |
| `earlier_findings` | The `findings` of the last answer, unchanged |
| `answers` | One for each of them, by its number: `fixed`, with where; `not right`, with file and line, output, or the requirement, copied; `left`, with the reason, only when it does not block |

- **Facts only.** Copy, do not summarize. Leave out opinions, explanations, plan discussion and how sure you are, and do not
  say what is fine or where to look.
- **Show the output, do not claim.** "The tests pass", "already reviewed" and "safe" do not belong in the request: such claims
  have made reviewers let known bugs through.
- **Your own reasons are not "settled".** Only what the user or the job's requirements say goes there. Tell a reason of your
  own to the user, not to the reviewer.
- **Start it without your conversation.** Some tools can hand yours on to a new agent; that is no new reviewer.

## 3. What the reviewer does

- Only reads: does not edit the result, start other agents, talk to the user or write the log.
- Stops when the request file lacks the user's words, the done criteria or the result, and answers only
  `{"verdict": "no review", "missing": ["result"]}`, with what is missing.
- Takes commit messages, the text of the PR, comments in the code and the worker's answers as claims, and checks them.
- In the first round, reads every change, not only the parts it was pointed to.
- In every round, reruns the checks itself, and opens the evidence for each done criterion.
- Sees whether the tests really check the criteria.
- Names every place that has the same fault, not only the first one.
- In a later round, looks at three things. The rest of the change is there to compare with:
  - whether each earlier finding is settled, and whether the worker's answer to it is right
  - what changed since the last review
  - what those changes affect, also in files nobody changed: code that calls the changed part, a document with the same
    rule
- Reads every change again when the fixes changed the approach or the structure.

## 4. What can block

Every finding about what the job made, changed or broke gets one of four levels, the same in every round. A problem that was
there before the job goes into `before_the_job` without a level, and the worker reports it as a possible new job.

The four meanings come from [Google's review prompt][google]. What blocks, and the rules below the table, are this
repository's own.

| Level | Meaning | Blocks |
|---|---|---|
| 🔴 `critical` | It fails in real use, opens a security hole, leaks a secret, loses or damages data, or does other grave harm | Yes |
| 🟠 `high` | It can cause a significant problem, a defect or a clear slowdown | Yes |
| 🟡 `medium` | It departs from good practice, or makes later work harder | No, a note |
| 🟢 `low` | Typos, wording, formatting, taste | No, a note |

- At least 🟠: an unmet done criterion, a change nobody asked for, a check that cannot be trusted, two rules that contradict
  each other. The one exception: a document and what it describes disagree, and the other side could not be changed in this
  job (section 1 of [verification](verification.md)). That is 🟡.
- Google gives a finding in a document or a test 🟡 at most. Here both are judged like code, by the harm they do.
- Each finding has a location, and a way to reproduce it or evidence.

## 5. The answer

The reviewer answers with this JSON and nothing around it. The verdict is `blocked` when there is at least one 🔴 or 🟠 finding,
otherwise `pass`. Whoever asked for the review saves the answer unchanged as `review-<round>.json` next to the request.

```json
{
  "verdict": "blocked",
  "findings": [
    {"level": "high", "where": "auth/session.go:42", "problem": "The new token is not saved",
     "evidence": "TestRenew fails when it runs twice", "fix": "Save it before the answer is sent"},
    {"level": "low", "where": "auth/session.go:12", "problem": "Typo in a comment", "evidence": "\"tokne\"", "fix": ""}
  ],
  "before_the_job": ["auth/login.go:80 ignores an error"],
  "checked": ["go test ./... at de52dd7: exit code 1, TestRenew fails"]
}
```

- `evidence` is what shows the problem: a way to reproduce it, output, or the two places that disagree.
- `fix` may be empty when the finding does not block.
- `checked` names what the reviewer ran or opened itself, each with what it showed.

## 6. After a block

1. The worker checks whether each blocking finding is right. It fixes those that are, and answers the others with evidence.
2. It writes for each finding how it was fixed, or why not, into the `answers` of the next request, with the commit or state
   that was reviewed last.
3. It reruns the affected checks.
4. A new reviewer looks at the result again.

After three blocks, stop and ask the user.

## 7. Reviewing the whole repository

This is separate from the review of a job. It looks at everything, not at one change.

- A pipeline of its own is to run it regularly. Until there is one, it is done when the user orders it.
- The request is that of section 2, with `files` as the result. Every defect gets a level in `findings`, however old it is, and
  `before_the_job` stays empty.
- When it is split, each part has its own reviewer and its own folder in `out/`. They may run at the same time.
- What it finds becomes new jobs. It does not block the jobs that are running.

## Limits

- The reviewer is a model too. It can miss things and report wrong findings.

[google]: https://github.com/google-github-actions/run-gemini-cli/blob/main/.github/commands/gemini-review.toml
