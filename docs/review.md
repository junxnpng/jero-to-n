---
name: review
description: Who reviews a finished result, what the reviewer gets, does and answers, and what happens after a block. Read it when asking for a review and when you are the reviewer
status: draft
---

# How to review

[한국어](review.ko.md)

The agent that built the result does not review it. A new agent starts without the conversation, so it does not inherit the
worker's assumptions. Whether a job may skip the review is in section 4 of [verification](verification.md).

Look at the finished result once, properly. Do not review every intermediate step.

If you are the reviewer, sections 3 to 5 are your job.

## 1. Who reviews

- **A higher model than the worker's.** Another vendor's is fine. The order is in
  [personal/models.md](../personal/models.md); do not guess it. When several models built the result, the reviewer is above
  the highest of them.
- **If there is no higher model,** or the tool can start a new agent but not choose its model, a new agent on the same level
  reviews: another vendor's if one is available, otherwise the same model. The report says so.
- **If the tool cannot start a new agent,** prepare what the reviewer gets, and ask the user to open a review session with
  it. Until then the review is "not checked".

## 2. What the reviewer gets

| Round | Gets |
|---|---|
| First | The request and done criteria, the result, how to run the checks, and the path of this document |
| Later | The same, the earlier findings with the worker's written answer to each, and what changed since the last review |

It never gets the worker's explanation of the job, plan discussion or confidence.

## 3. What the reviewer does

- In the first round, reads every change, not only the parts it was pointed to.
- Reruns the checks itself, and opens the evidence for each done criterion.
- Sees whether the tests really check the criteria.
- In a later round, looks at three things. The rest of the change is there to compare with:
  - whether each earlier finding is settled, and whether the worker's answer to it is right
  - what changed since the last review
  - what those changes affect, also in files nobody changed: code that calls it, a document with the same rule
- Reads every change again when the fixes changed the approach or the structure.
- Does not edit the result.

## 4. What can block

Only these four. Other opinions are notes.

1. An unmet done criterion
2. A new defect
3. A change nobody asked for
4. A check that cannot be trusted

In a later round, a defect in a part that neither changed since the last review nor is affected by those changes blocks only
when it is serious: a done criterion is not met, data can be lost, a secret can leak, two rules contradict each other, or
the result does not do what was asked. Otherwise it is a note.

Each finding has a location, and a way to reproduce it or evidence.

## 5. The answer

`blocked` when there is at least one blocking finding, otherwise `pass`.

```markdown
Verdict: pass | blocked

Blocking: ("none" when it passes)
- <file:line or section>: <problem, with evidence>. <proposed fix>

Notes:
- <what does not block>
```

## 6. After a block

1. The worker checks whether each blocking finding is right. It fixes those that are, and answers the others with evidence.
2. It writes down for each one how it was fixed, or why not, and which commit or state was reviewed, so that the next reviewer
   can see what changed since.
3. It reruns the affected checks.
4. A new reviewer looks at the result again.

After three blocks, stop and ask the user.

## 7. Reviewing the whole repository

This is separate from the review of a job. It looks at everything, not at one change.

- It is done when the user orders it. When several large changes have piled up, the chief proposes it.
- What it finds becomes new jobs. It does not block the jobs that are running.

## Limits

- The reviewer is a model too. It can miss things and report wrong findings.
