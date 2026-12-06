# Severity

Three values. The verifier assigns the final severity of every finding (one exception below).

| Severity | Criteria |
|---|---|
| `high` | The change breaks its intent or an acceptance criterion, loses data, or opens a security hole. Nothing else is high, except what the repository's review rules (its "High in this repository" list) name as high. |
| `medium` | Wrong behaviour on a path that can be reached, and none of the high cases. |
| `low` | A real defect, but minor: an edge case that is hard to reach, a misleading error, a small resource waste. At most 3 per review. |

Not a finding at any severity: style, lint items, naming, test strength, missing tests,
problems that existed before the change (for a defect: the same input already went wrong at
the merge base; an unmet acceptance criterion always counts), anything the `verify` summary already failed.

A finding is `high` only when the claim states the concrete case: which criterion fails, which
data is lost, or which hole opens and how it is reached.

## Who decides

- The verifier decides the final severity of every confirmed finding.
- Exception: a candidate from the intent check (verdict `not met`) carries the criterion's
  text in its claim and is `high` by rule. The verifier still has to confirm it, and it can
  never be dropped as `pre-existing`: the change was asked to meet the criterion. When it
  overlaps a defect candidate, the intent row is the one kept (SKILL.md stage 10).
- The verifier gets this table and the review rules of the base branch (`packet/rules.md`),
  so a repository's "High in this repository" list counts for the final severity.
- A severity written by the find role or by a built-in source is used only to order
  candidates before verification (SKILL.md stage 9). It never becomes the final severity.

## Mapping from other sources (ordering only)

| Source | Its value | Ordered as | Other handling |
|---|---|---|---|
| find role | `high` / `medium` / `low` | same | none |
| intent check | `not met` | high (final, by rule) | `met` and `cannot tell` are not candidates; they go to the report's acceptance criteria section |
| built-in code review | `important` | medium | ordinary candidate |
| built-in code review | `nit` | low | ordinary candidate |
| built-in code review | `pre_existing` | - | dropped before verification, reason `pre-existing` |
| built-in code review | any other word, or none | medium | ordinary candidate |
| built-in security review | `High` / `Medium` / `Low` | high / medium / low | ordinary candidate |
| Codex review | `[P0]`, `[P1]` / `[P2]` / `[P3]` | high / medium / low | ordinary candidate; no tag: medium. Tags assumed, not yet observed on this machine (the model is refused for the account) |
| candidates file | its `severity` | same; missing: medium | ordinary candidate |

## Cap

- At most 3 `low` findings in `findings.json`. The ones with the strongest evidence stay
  (a repro that failed as claimed beats a cited code path). The rest go to `dropped.json`
  with reason `over-low-cap`.
- `bin/check_findings.py` rejects a file with more than 3 `low`.
- No cap on `high` and `medium`.
- With no findings the report says "none".
