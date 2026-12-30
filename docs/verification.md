---
name: verification
description: How to check a job before calling it done, and the evidence to leave. Read it when setting done criteria and when verifying a result
status: draft
---

# How to verify

[한국어](verification.ko.md)

One principle: **a criterion without evidence is "not checked", not a pass.**

## 1. Order

1. Before building, choose how to check each done criterion from [verification-methods](verification-methods.md).
2. Run each new check on the state before the job too. One that looks for the change must fail there; one that shows that the
   rest is unchanged must pass there. Otherwise fix the check first.
3. The worker runs the cheap checks first and fixes what fails.
4. A new agent without the context of the job reviews the final result, as [review](review.md) says.
5. After any fix, rerun the affected checks on the final result. An earlier pass does not carry over.

When a document describes what was changed, or the other way round, "both sides agree" is a done criterion as well: find the
other side as section 2 of [workflow](workflow.md) says, and check it with `fact-match`. If it could not be changed in this
job, the result is `fail`, with the reason; that alone does not block the review.

## 2. What settles it

| Way | When | Evidence |
|---|---|---|
| Run | A command can settle it. Prefer this one | The command, its exit code, the key lines of output |
| Inspect | Running cannot settle it. The worker looks, and the reviewer looks again | File and line, a screenshot, a link to the source |
| User | Taste, or something only the user knows | The user's answer. Without one, leave it "not checked" and say so |

There are three results: `pass`, `fail` and `not checked`.

Evidence that is text, such as a source, a log or another agent's report:

- Quote only what was opened and compared with the original. A summary, also one by another agent, only points to evidence.
- Keep the conditions when shortening: out of how many, of which group, in which setup, by which definition.
- Give a strong conclusion ("the only one", "disproved", "always") with the conditions under which it holds, or weaken it.

## 3. Methods for each kind of job

A starting point, not a fixed list; [verification-methods](verification-methods.md) explains each method and how to choose
one. Say why when a default is left out.

| Kind | Start with | Add when it fits |
|---|---|---|
| New feature | `end-to-end`, `unit-test`, `before-after` | `property-test`, `integration-test`, `contract-test` |
| Bug fix | `before-after`, `regression-test` | `bisect`, `sanitizer` |
| Refactoring | `regression-test`, `differential-test`, `static-analysis` | `snapshot-test`, `mutation-test` |
| Performance, also as an evaluation test | `benchmark-compare`, `profiling` | `setup-randomization`, `use-method`, `load-test` |
| Evaluation test: does it run as expected | `smoke-test`, `end-to-end`, `state-readback` | `load-test`, `repro-checklist` |
| Evaluation test: comparing the scores of models | `baseline`, `held-out-eval`, `repro-checklist` | `ablation`, `training-sanity` |
| Prompt, agent | `task-eval` | `model-judge` |
| Data move or processing | `reconciliation`, `data-validation` | `restore-test` |
| Research | `source-trace` | `claim-check`, `lateral-reading`, `evidence-grade` |
| Document | `fact-match`, `doc-examples`, `link-check` | `fresh-reader`, `claim-check` |
| Screen, UI | `end-to-end`, `visual-diff` | `accessibility-check`, `fresh-reader`, `user-check` |
| Settings, system, deployment | `dry-run`, `state-readback` | `smoke-test`, `canary`, `restore-test`, `fault-injection` |
| Security | `threat-model`, `static-analysis`, `secret-scan` | `vulnerability-scan`, `fuzzing` |

A code job also runs the build, the repository's own formatter and linter, the tests of the changed parts, and the whole test
suite (`regression-test`).

## 4. Matching the risk

| Risk | Examples | Verification |
|---|---|---|
| Low | A typo, a change of a few lines that does little harm if it is wrong, a short answer | The related checks. The review may be skipped; say that it was |
| Normal | Most jobs | The methods of section 3, and one review |
| High | Authentication, cryptography, concurrency, data migration, deployment, anything hard to undo | As normal, and an agent that does not know the implementation writes tests first from the done criteria alone. The report lists it under "For you to look at" |

Risk is the harm if it goes wrong, not how hard the job is. It is settled before the start, in the "Risk" field of
[workflow](workflow.md). When in doubt, go one level up.

## 5. What not to do

- When an existing test or checker setting is wrong, stop and ask. Do not change it to get a pass.
- Do not rerun a failing check unchanged until it passes. If it fails sometimes, report how many times out of how many.
- Do not write code that passes only the test inputs, and do not hide errors.
- Do not guess the result of a check that was not run.

## 6. Report

Use this form when a job had a review or more than one done criterion. For a smaller one, a sentence with the check and its
result is enough. In a report to the user, use the Korean form in [verification.ko.md](verification.ko.md).

```markdown
Result: pass | fail | partly not checked
Target: <commit or file>

| Done criterion | Method name | Result | Evidence |
|---|---|---|---|

Review: <done by a new agent, with blocking findings and what was done | skipped, with the reason | not checked, with the reason>
Not checked: <items and reasons, or "none">
For you to look at: <items, or "none">
```

The result as a whole is `fail` when one criterion failed. When none failed but one was not checked, it is `partly not checked`.

## Limits

- If the done criteria were badly chosen, everything can pass and the result can still not be what was wanted.
