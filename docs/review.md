---
name: review
description: Who reviews a finished result, what the reviewer gets, does and answers, and what happens after a block. Read it when asking for a review and when you are the reviewer
status: agreed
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
- **If the tool cannot start a new agent,** prepare what the reviewer gets, and ask the user to open a review session with
  it. Until then the review is "not checked".

## 2. What the reviewer gets

Whoever starts the reviewer fills in this form and sends nothing else. The last three lines are for the second round and later.

```markdown
You are the reviewer. Read <path of this document> first and work as its sections 3 to 5 say.

Round: <number>
Request: <the user's words, copied>
Done criteria: <copied from the confirmed fields>
Not to be touched: <copied from the confirmed fields>
Settled: <limits and trade-offs the user already decided, copied, each with where it was decided | none>
Result: <repository, the commit it started from and the commit to review, or the diff or file>
Already run: <command, at which commit, and its output or the path of the log>
Checks: <commands to run, and what they should print>
Limits: read only. Do not start other agents, talk to the user or write the log. <others of this job>

Changed since the last review: <diff, or the id of the commit reviewed last>
Earlier findings: <copied unchanged>
Answer to each: <fixed, and where | not right: file and line, command with output, or the requirement, copied>
```

- **Facts only.** Copy, do not summarize. Leave out opinions, explanations, plan discussion and how sure you are, and do not
  say what is fine or where to look.
- **Show the output, do not claim.** "The tests pass", "already reviewed" and "safe" do not belong in the form: such claims
  have made reviewers let known bugs through.
- **Your own reasons are not "settled".** Only what the user or the job's requirements say goes there. Tell a reason of your
  own to the user, not to the reviewer.
- **Start it without your conversation.** Some tools can hand yours on to a new agent; that is no new reviewer.

## 3. What the reviewer does

- Stops and names what is missing when the form lacks the request, the done criteria or the result.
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
- Does not edit the result.

## 4. What can block

Every finding about what the job made, changed or broke gets one of four levels, the same in every round. A problem that was
there before the job goes into the notes without a level, and the worker reports it as a possible new job.

The four meanings come from [Google's review prompt][google]. What blocks, and the rules below the table, are this
repository's own.

| Level | Meaning | Blocks |
|---|---|---|
| 🔴 Critical | It fails in real use, opens a security hole, leaks a secret, loses or damages data, or does other grave harm | Yes |
| 🟠 High | It can cause a significant problem, a defect or a clear slowdown | Yes |
| 🟡 Medium | It departs from good practice, or makes later work harder | No, a note |
| 🟢 Low | Typos, wording, formatting, taste | No, a note |

- At least 🟠: an unmet done criterion, a change nobody asked for, a check that cannot be trusted, two rules that contradict
  each other. The one exception: a document and what it describes disagree, and the other side could not be changed in this
  job (section 1 of [verification](verification.md)). That is a note.
- Google gives a finding in a document or a test 🟡 at most. Here both are judged like code, by the harm they do.
- Each finding has a location, and a way to reproduce it or evidence.

## 5. The answer

`blocked` when there is at least one blocking finding, otherwise `pass`.

```markdown
Verdict: pass | blocked

Blocking: ("none" when it passes)
- <🔴 or 🟠> <file:line or section>: <problem, with evidence>. <proposed fix>

Notes:
- <🟡 or 🟢> <what does not block>
- Before the job: <a problem that was already there>
```

## 6. After a block

1. The worker checks whether each blocking finding is right. It fixes those that are, and answers the others with evidence.
2. It writes down for each one how it was fixed, or why not. It also notes which commit or state was reviewed, so that the next
   reviewer can see what changed since.
3. It reruns the affected checks.
4. A new reviewer looks at the result again.

After three blocks, stop and ask the user.

## 7. Reviewing the whole repository

This is separate from the review of a job. It looks at everything, not at one change.

- A pipeline of its own is to run it regularly. Until there is one, it is done when the user orders it.
- What it finds becomes new jobs. It does not block the jobs that are running.

## Limits

- The reviewer is a model too. It can miss things and report wrong findings.

[google]: https://github.com/google-github-actions/run-gemini-cli/blob/main/.github/commands/gemini-review.toml
