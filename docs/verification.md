---
name: verification
description: How to check work before calling it done, and the evidence to leave. Read it when setting done criteria and when verifying a result
status: draft
---

# How to verify

[한국어](verification.ko.md)

This decides what counts as evidence that work is done. There is one principle: **a criterion without evidence is "not
checked", not a pass.**

## 1. Order

1. Before building, choose how to check each done criterion from [verification-methods](verification-methods.md).
2. Run each new check on the state before the work too. A check that passes there does not detect the change.
3. The builder runs the cheap checks first and fixes what fails.
4. A new agent without the context of the work reviews the final result, as [review](review.md) says.
5. After any fix, rerun the affected checks on the final result. An earlier pass does not carry over.

When a document describes what was changed, or the other way round, "both sides agree" is a done criterion as well. Section 2
of [workflow](workflow.md) says how to find the other side; `fact-match` checks it. If the other side could
not be changed in this job, the result is `fail`, with the reason. Such a `fail` alone does not block the review.

## 2. Who settles it

| Way | When | Evidence |
|---|---|---|
| Run | A command can settle it. Prefer this one | The command, its exit code, the key lines of output |
| Inspect | Running cannot settle it. The builder looks, and the reviewer looks again | File and line, a screenshot, a link to the source |
| User | Taste, or something only the user knows | The user's answer. Without one, leave it "not checked" and say so |

There are three results: `pass`, `fail` and `not checked`.

Evidence that is text, such as a source, a log or another agent's report:

- Quote only what was opened and compared with the original. A summary in between, also one by another agent, is a pointer to
  the evidence, not the evidence.
- Keep the conditions when shortening: out of how many, of which group, in which setup, by which definition.
- Give a strong conclusion ("the only one", "disproved", "always") together with the conditions under which it holds. If they
  are not known, weaken the conclusion.

## 3. Methods for each kind of work

A starting point, not a fixed list. The methods are explained in [verification-methods](verification-methods.md), which is
the single source for them. Choose what would show each criterion to be wrong, and say why when a default is left out.

| Kind | Start with | Add when it fits |
|---|---|---|
| New feature | `end-to-end`, `unit-test`, `before-after` | `property-test`, `integration-test`, `contract-test` |
| Bug fix | `before-after`, `regression-test` | `bisect`, `sanitizer` |
| Refactoring | `regression-test`, `differential-test`, `static-analysis` | `snapshot-test`, `mutation-test` |
| Performance | `benchmark-compare`, `profiling` | `setup-randomization`, `use-method`, `load-test` |
| Experiment, machine learning | `baseline`, `held-out-eval`, `repro-checklist` | `ablation`, `training-sanity` |
| Prompt, agent | `task-eval` | `model-judge` |
| Data move or processing | `reconciliation`, `data-validation` | `restore-test` |
| Research | `source-trace` | `claim-check`, `lateral-reading`, `evidence-grade` |
| Document | `fact-match`, `doc-examples`, `link-check` | `fresh-reader`, `claim-check` |
| Screen, UI | `end-to-end`, `visual-diff` | `accessibility-check`, `fresh-reader`, `user-check` |
| Settings, system, deployment | `dry-run`, `state-readback` | `smoke-test`, `canary`, `restore-test`, `fault-injection` |
| Security | `threat-model`, `static-analysis`, `secret-scan` | `vulnerability-scan`, `fuzzing` |

Code work also runs the build, the repository's own formatter and linter, the tests of the changed parts, and the whole test
suite (`regression-test`).

## 4. Matching the risk

| Risk | Examples | Verification |
|---|---|---|
| Low | A typo, a change of a few lines, a short answer | The related checks. The review may be skipped; say that it was |
| Normal | Most work | The methods of section 3, and one review |
| High | Authentication, cryptography, concurrency, data migration, deployment, anything hard to undo | As normal, and an agent that does not know the implementation writes tests first from the done criteria alone. The user looks at it too |

When in doubt, go one level up.

## 5. What not to do

- Do not delete or weaken existing tests or checker settings to get a pass. If a test is wrong, stop and ask.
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

Review: <done by a new agent, with blocking findings and what was done | skipped, with the reason>
Not checked: <items and reasons, or "none">
For you to look at: <items, or "none">
```

## Limits

- If a done criterion is wrong, everything can pass and the result can still not be what was wanted.
