---
name: verification
description: How to check a job before calling it done, and the evidence to leave. Read it when setting done criteria and when verifying a result
status: agreed
covers:
  - scripts/check-json.sh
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
| Evaluation test: comparing the scores of models | `baseline`, `held-out-eval`, `repro-checklist` | `benchmark-compare`, `ablation`, `training-sanity` |
| Prompt, agent | `task-eval` | `model-judge` |
| Data move or processing | `reconciliation`, `data-validation` | `restore-test` |
| Research | `source-trace` | `claim-check`, `lateral-reading`, `evidence-grade` |
| Document | `fact-match`, `doc-examples`, `link-check` | `fresh-reader`, `claim-check` |
| Screen, UI | `end-to-end`, `visual-diff` | `accessibility-check`, `fresh-reader`, `user-check` |
| Settings, system, deployment | `dry-run`, `state-readback` | `smoke-test`, `canary`, `restore-test`, `fault-injection` |
| Security | `threat-model`, `static-analysis`, `secret-scan` | `vulnerability-scan`, `fuzzing` |

A code job also runs the build (`build`), the repository's own formatter and linter (`static-analysis`), the tests of the
changed parts, and the whole test suite (`regression-test`).

## 4. Matching the risk

| Risk | Examples | Verification |
|---|---|---|
| Low | A typo, a change of a few lines that does little harm if it is wrong, a short answer | The related checks. The review may be skipped; say that it was |
| Normal | Most jobs | The methods of section 3, and one review |
| High | Authentication, cryptography, concurrency, data migration, deployment, anything hard to undo | As normal, and an agent that does not know the implementation writes tests first from the done criteria alone. The report names these tests in `look_at`, so that the user looks at them |

Risk is the harm if it goes wrong, not how hard the job is. It is settled before the start, in the "Risk" field of
[workflow](workflow.md). When in doubt, go one level up.

## 5. What not to do

- When an existing test or checker setting is wrong, do not change it to get a pass. Ask, as section 3 of [guards](guards.md)
  says.
- Do not rerun a failing check unchanged until it passes. If it fails sometimes, report how many times out of how many.
- Do not write code that passes only the test inputs, and do not hide errors.
- Do not guess the result of a check that was not run.

## 6. Report

For a job that had a review or more than one done criterion. For a smaller one, a sentence with the check and its result is
enough.

**To another agent: `out/report.json`** in the job's folder. A session without a chief shows the user the list below and needs
no file.

```json
{
  "job": "1228-login-bug",
  "target": "https://github.com/example/my-app/pull/12, commit a1b2c3d",
  "criteria": [
    {"criterion": "Login works after the token expires", "method": "before-after", "result": "pass",
     "evidence": "go test ./auth: exit 0; the new test fails on the commit before"},
    {"criterion": "It works on Linux too", "method": "end-to-end", "result": "not checked",
     "evidence": "no Linux machine here"}
  ],
  "review": {"result": "pass", "rounds": 2, "note": "1 blocking finding, fixed"},
  "not_checked": ["Logging in from two devices at once: not part of the request"],
  "look_at": ["auth/session.go:42, how long a token holds"]
}
```

- `criteria` holds every done criterion of `job.json`, in the same words; more may be added.
- `result` of a criterion is `pass`, `fail` or `not checked`. `evidence` is what section 2 asks for, or, when it was not
  checked, the reason. Long output stays in a file; give its path.
- `result` of the review is `pass`, `blocked`, `skipped` or `not checked`. `note` says what the blocking findings were and what
  was done; for a skipped or missing review, why.
- `not_checked` holds what else was not checked and may matter, with the reason. `look_at` holds what the user should look at,
  also problems from before the job that the review found.
- Do not write the result as a whole. `scripts/check-json.sh out/report.json` works it out: `fail` when a criterion failed or
  the review blocks; otherwise `partly not checked` when a criterion or the review was not checked; otherwise `pass`. It refuses
  a result without evidence, and a report that leaves out a done criterion of the `job.json` one folder up. Whether the evidence
  is right is for the review.

**To the user: a list in Korean,** in the form of [verification.ko.md](verification.ko.md), section 6. No table: long commands
and paths break it on a narrow screen. The result comes first, then what failed, what was not checked and what passed. Leave out
a group that is empty.

## Limits

- If the done criteria were badly chosen, everything can pass and the result can still not be what was wanted.
