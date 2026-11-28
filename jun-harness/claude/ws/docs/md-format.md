# Formats

## STATE.md (at most 6 KB)
Five fields, in this order:
1. **Goal**: one line, from TASK.md.
2. **Now**: the current step.
3. **Done and verified**: what is finished, each with its evidence (command, file, commit).
4. **Decisions and failures**: what was chosen or tried and why.
5. **Next**: the next step and how it will be verified.

## Reports (`reports/<date>-<title>.md`)
Start with: conclusion, decisions to make, evidence locations. Then the details. Mark
guesses as guesses and what was not checked as not checked. Give file:line, commits and
addresses as evidence.

## Review result (`out/review.md`)
Three header lines, `verdict:`, `open_high:`, `target:`, then the findings, most severe
first, each with location and a failure scenario.
