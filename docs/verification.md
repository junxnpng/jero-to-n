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

1. Before building, choose how to check each done criterion.
2. Run each new check on the state before the work too. A check that passes there does not detect the change.
3. The building session runs the cheap checks first and fixes what fails.
4. A fresh session verifies the final result.
5. After any fix, rerun the affected checks on the final result. An earlier pass does not carry over.

## 2. Methods

| Method | When | Evidence |
|---|---|---|
| Run | A command can settle it. Prefer this one | The command, its exit code, the key lines of output |
| Inspect | Running cannot settle it. A fresh session looks | File and line, a screenshot, a link to the source |
| User | Taste, or something only the user knows | The user's answer. Without one, leave it "not checked" and say so |

There are three results: `pass`, `fail` and `not checked`.

## 3. What to check for each kind of work

| Kind | Always check |
|---|---|
| New feature | Run it from start to end the way a user would. Try bad input too |
| Bug fix | Reproduce it before fixing. The test that reproduces it fails before the fix and passes after |
| Refactoring | The existing tests pass unedited. The same input gives the same output before and after |
| Performance, experiments | Measure several times under the same conditions as the baseline. Record the environment, settings, number of runs, spread, and where the raw output is |
| Research | Read the source of every claim and link it. Look at its date and the version it covers. Mark what was seen only in a search summary, and what is a guess. Look for evidence against the claim too |
| Documents | Compare commands, paths, numbers and links with the real ones |
| Settings, system changes | Read the state back after the change. Check that there is a way to undo it |

Code work adds the build, the repository's own formatter and linter, the tests of the changed parts, and the whole test
suite. If a failure in the suite was there before, show that it also fails on the base.

## 4. Matching the risk

| Risk | Examples | Verification |
|---|---|---|
| Low | A typo, a change of a few lines, a short answer | The related checks. The fresh session may be skipped; say that it was |
| Normal | Most work | All of section 3, and one verification by a fresh session |
| High | Authentication, cryptography, concurrency, data migration, deployment, anything hard to undo | As normal, and a session that does not know the implementation writes tests first from the done criteria alone. The user looks at it too |

When in doubt, go one level up.

## 5. Verification by a fresh session

- **It gets:** the request and done criteria, the result, and how to run the checks. It does not get the building session's
  explanation or confidence.
- **It does:** rerun the checks itself, open the evidence for each criterion, and see whether the tests really check the
  criteria. It does not edit the result.
- **Model:** it may be a different model from the builder. That makes repeating the same assumption less likely.
- **Four things can block:** an unmet criterion, a new defect, a change nobody asked for, a check that cannot be trusted.
  Other opinions are only noted.
- Each finding has a location and a way to reproduce it or evidence. The building session checks whether a finding is right,
  fixes it if so, and answers with evidence if not.
- When it blocks, the building session fixes the result and it is verified again. After three blocks, stop and ask the user.

Do not review every intermediate step. Look at the finished result once, properly.

## 6. What not to do

- Do not delete or weaken existing tests or checker settings to get a pass. If a test is wrong, stop and ask.
- Do not rerun a failing check unchanged until it passes. If it fails sometimes, report how many times out of how many.
- Do not write code that passes only the test inputs, and do not hide errors.
- Do not guess the result of a check that was not run.

## 7. Report

```markdown
Result: pass | fail | partly not checked
Target: <commit or file>

| Done criterion | Method | Result | Evidence |
|---|---|---|---|

Fresh session: <done, with blocking findings and what was done | skipped, with the reason>
Not checked: <items and reasons, or "none">
For you to look at: <items, or "none">
```

## Limits

- If a done criterion is wrong, everything can pass and the result can still not be what was wanted.
- The fresh session is a model too. It can miss things and report wrong findings.
