---
name: review
description: Who reviews a finished result, what the reviewer gets, does and answers, and what happens after a block. Read it when asking for a review and when you are the reviewer
status: draft
---

# How to review

[한국어](review.ko.md)

The agent that built the result does not review it. A new agent starts without the conversation, so it does not inherit the
builder's assumptions. Whether a job may skip the review is in section 4 of [verification](verification.md).

Look at the finished result once, properly. Do not review every intermediate step.

If you are the reviewer, sections 3 to 5 are your work.

## 1. Who reviews

- **A higher model than the builder's.** Another vendor's is fine. The order is in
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
| Later | The same, and the earlier findings with the builder's written answer to each |

It never gets the builder's explanation of the work, plan discussion or confidence.

## 3. What the reviewer does

- Reads every change, not only the parts it was pointed to.
- Reruns the checks itself, and opens the evidence for each done criterion.
- Sees whether the tests really check the criteria.
- In a later round, also judges the builder's answers to the earlier findings.
- Does not edit the result.

## 4. What can block

Only these four. Other opinions are notes.

1. An unmet done criterion
2. A new defect
3. A change nobody asked for
4. A check that cannot be trusted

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

1. The builder checks whether each blocking finding is right. It fixes those that are, and answers the others with evidence.
2. It writes down for each one how it was fixed, or why not.
3. It reruns the affected checks.
4. A new reviewer looks at the result again.

After three blocks, stop and ask the user.

## Limits

- The reviewer is a model too. It can miss things and report wrong findings.
