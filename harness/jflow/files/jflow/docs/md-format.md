# Formats

## STATE.md (at most 6 KB)
Five fields, in this order:
1. **Goal**: one line, from TASK.md.
2. **Now**: the current step.
3. **Done and verified**: what is finished, each with its evidence (command, file, commit).
4. **Decisions and failures**: what was chosen or tried and why.
5. **Next**: the next step and how it will be verified.

## ROUNDS.md (the previous-round table, next to STATE.md)
Written by the author before a review is requested again. One row per blocking finding of
every earlier round; no size limit:
```
| Round | Result file | Finding (one line) | Handling |
|---|---|---|---|
| 1 | /full/path/of/the/result.md | what the finding said | fixed |
| 1 | /full/path/of/the/other/review.md | what it said | deferred: <reason from STATE> |
```
Result file: the path from the fix message. Handling: `fixed` or `deferred: <reason>`.
`jflow request review` stores the table rows (the lines that start with `|`; other text in
the file is left out) and the next reviewers get them; the earlier review texts are not
given. Nothing checks the rows, and a request without the file says so. The file must be a
regular file.

## Reports (`reports/<date>-<title>.md`)
Start with: conclusion, decisions to make, evidence locations. Then the details. Mark
guesses as guesses and what was not checked as not checked. Give file:line, commits and
addresses as evidence.

## Review result (`out/review.md`)
Three header lines, `verdict:`, `open_high:`, `target:`, then the findings, most severe
first, each with its severity (High, Medium blocking, Medium or Low), location and a failure
scenario. Which severity blocks: `review-rules.md`.
