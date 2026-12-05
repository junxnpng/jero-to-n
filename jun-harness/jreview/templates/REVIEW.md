# Review rules for this repository

Copy this file to the repository root as `REVIEW.md` and edit it. jreview reads it from the
base branch, never from the change under review, so a change cannot edit the rules it is
reviewed under. Keep it short: a reviewer reads all of it every time.

## High in this repository

On top of the general rule (breaks an acceptance criterion, loses data, opens a security
hole), these count as high here. The verifier uses this list when it sets the final severity:

- <for example: any change to how money amounts are rounded>
- <for example: a request handler that skips the tenant check>

## Paths that need extra care

- <path/or/glob/>: <why: for example, shared by every service>
- <path/or/glob/>: <why>

## Never report

- Style, formatting, naming, docstring wording, type hints.
- Test strength or missing tests (the verification tool measures them).
- Problems that were already there before the change.
- <anything else this repository treats as noise>

## Context a reviewer needs

- <one line: for example, "all timestamps are UTC; local time only at the edges">
