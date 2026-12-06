# Default review rules

Used as `packet/rules.md` when the base branch has no `REVIEW.md`.

Look for two things only:

1. Whether the change meets its intent and its acceptance criteria.
2. Behaviour and security defects that this change adds: wrong results on a reachable path,
   crashes, lost or corrupted data, broken error handling, races, injection, missing
   authorization or validation, secrets leaked by run-time behaviour (logs, responses, errors).

Do not report:

1. Style and lint items: formatting, naming, comments, docstring wording, type hints, imports.
2. Test strength: missing tests, weak assertions, coverage. A defect in test code that makes a
   test pass wrongly is also out of scope here; the verification tool measures it.
3. Problems that existed before the change. A defect counts only if the change adds it or makes
   it reachable. An acceptance criterion of the change that is not met always counts.
4. Secrets committed as literals in the diff: the verification tool's intake layer settles
   them, and without a `verify` record the report lists them as "not checked". Injection and
   missing validation are still looked for, even where a static security rule may flag the
   same line.

Never run build, lint or tests to look for defects. A repro written to confirm one claim is
the only code a review runs.
