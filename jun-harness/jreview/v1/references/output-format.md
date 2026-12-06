# Output format

Every file of one run is in the run folder `<repo>/.jreview/<UTC timestamp>-<short head sha>/`:

```
packet/              diff.patch, intent.md, acceptance.md, rules.md, verify-summary.md
candidates/          raw output per source: <source>.txt
verifiers/           raw reply per verifier: <candidate id>.txt
candidates.json      one row per merged candidate and its outcome
findings.json        confirmed findings (layer-7 format); absent when the run failed
findings.invalid.json  only when findings.json failed the checker twice
dropped.json         every candidate that is not in findings.json, with the reason
report.md            the readable report; written first as the one line
                     "status: failed (not finished)" and replaced last
```

## `findings.json`

The layer-7 format of the verification design (section 7.8), field for field.
`bin/check_findings.py <file>` accepts exactly this; every rule below is enforced by it.

```json
{
  "schema": 1,
  "reviewer": { "label": "jreview" },
  "findings": [
    {
      "id": "F1",
      "path": "mathlib/stats.py",
      "line": 16,
      "severity": "high",
      "claim": "median returns the upper middle value for an even-length list.",
      "repro": { "kind": "cmd", "cmd": "python3 -c '...'", "expect_exit": 3 }
    }
  ]
}
```

| Path | Accepted | Rejected |
|---|---|---|
| top level | an object with exactly the keys `schema`, `reviewer`, `findings` | anything else; any other key |
| `schema` | the integer `1` | missing; any other number; `true`; `1.0`; `"1"` |
| `reviewer` | an object with exactly the key `label` | missing; not an object; any other key |
| `reviewer.label` | a non-empty string | missing; empty or blank; not a string |
| `findings` | a list (may be empty) | missing; not a list |
| `findings[i]` | an object with exactly the keys `id`, `path`, `line`, `severity`, `claim`, `repro` (all required) | not an object; a missing key; any other key |
| `id` | a non-empty string, unique in the file | empty; not a string; a duplicate |
| `path` | a non-empty relative path with no `..` part that names a file | empty; starts with `/`, `\` or `~`; a drive letter (`C:`); contains a `..` part; ends with `/` or `\`; only `.` parts; leading or trailing whitespace; a control character (NUL, newline, ...); not a string |
| `line` | an integer >= 1 | 0 or less; `true`; `1.0`; a string |
| `severity` | `high`, `medium` or `low` | any other value, including `High` |
| `claim` | a non-empty string | empty or blank; not a string |
| `repro` | `null`, or one of the two objects below | anything else |
| `repro` (command) | exactly `kind: "cmd"`, `cmd` (non-empty string), `expect_exit` (integer) | a missing key; any other key; `cmd` empty or a list; `expect_exit` `true`, `1.0` or a string |
| `repro` (test) | exactly `kind: "test"`, `file` (non-empty relative path, no `..`), `test` (non-empty string), `expect: "fail"`, `code` (non-empty string) | a missing key; any other key; `expect` other than `"fail"`; an empty string; an absolute `file` or one with `..` |
| `repro.kind` | `"cmd"` or `"test"` | missing; any other value |
| whole file | at most 3 findings with `severity: "low"`; no key repeated in any object | 4 or more `low`; a key repeated in one object (`<json path>.<key>: duplicate key`); nesting too deep to parse (`$: nested too deeply`) |

Exit codes: 0 and `ok: N findings`; 1 and one line per problem (`<json path>: <what is
wrong>`), also for a file that is not JSON (`$: not valid JSON: ...`); 2 for a usage error or
a file that cannot be read.

The design (section 7.8) allows `repro` to be absent; this checker requires the key (with
`null` when there is no repro), so it is stricter than the design for files from other
reviewers.

Evidence, source and the self-checked repro result are not fields of `findings.json`; they go
into `report.md` and `candidates.json`.

## `candidates.json`

A JSON list, one row per merged candidate (stage 8), outcome filled at stage 11 (or 13):

```json
[
  { "candidate": "C1", "source": "find", "path": "mathlib/stats.py", "line": 16,
    "order_severity": "high", "claim": "...", "outcome": "F1" },
  { "candidate": "C2", "source": "candidates-file", "path": "mathlib/stats.py", "line": 16,
    "order_severity": "high", "claim": "...", "outcome": "dropped:unconfirmed" }
]
```

- `source`: `find`, `intent`, `code-review`, `security-review`, `codex-review`,
  `candidates-file`, or `previous` (a previous finding in a re-review).
- `order_severity`: the source's severity after the mapping of `severity.md`; used only for
  ordering.
- `outcome`: a finding id of `findings.json`; or `dropped:<reason>` with a reason of
  `dropped.json`; or, in a re-review, `resolved` for a previous finding. Every row has one.

## `dropped.json`

A JSON list. Each row has the finding fields (`id` = the candidate id, `path`, `line`,
`severity`, `claim`, `repro`) plus `source`, `reason` and, when there is one, `evidence`.
`severity` is the verifier's when it gave one, else the order severity.

| `reason` | Meaning | Written at |
|---|---|---|
| `unconfirmed` | the verifier could not confirm the claim | stage 9 |
| `verifier-failed` | the verifier failed, timed out or returned unusable output | stage 9, stage 14 |
| `duplicate-of:<id>` | same defect as the kept candidate `<id>` (in a re-review: the previous finding `<id>`) | stage 10 (and 13.2) |
| `pre-existing` | the defect is present at the merge base, or a built-in source marked it `pre_existing`; never an intent-check row | stage 8 (built-in mark), stage 9 (verifier, or its repro failed the same way in a merge-base worktree, 9.6) |
| `covered-by-verify` | the claim is about what a failed `verify` layer already settles | stage 8 |
| `not-verified` | over the candidate safety limit, never verified | stage 9 |
| `over-low-cap` | a fourth or later `low` | stage 11 |
| `below-high-in-re-review` | a new candidate in a re-review that is not `high` | stage 13 |

## Input: candidates file

The `candidates-file` source (settings) is a JSON list read like any other source:

```json
[ { "path": "a/b.py", "line": 3, "severity": "high", "claim": "...", "evidence": "..." } ]
```

`path`, `line`, `claim` are required; `severity` (default medium) and `evidence` are optional.
A file that does not parse, or a row without a required key, makes the source failed.

## `packet/verify-summary.md`

Written only when a `verify` record (`record.json`, design section 7.4) is given and its
`commit` equals the fixed head SHA; a record for another commit is not used. One line per
entry of `layers`, nothing else:

```
0 grade pass
3 tests fail
```

Format: `<n> <name> <status>`. No check details, logs, or verdict.

Rule for `covered-by-verify`: a candidate whose claim is about build, lint, types, a failing
test, test strength, a committed secret, or a cheap static security rule is dropped when the
layer that settles it has status `fail`: build, lint, types and cheap static security rules →
layer 2 `static`; a failing test → layer 3 `tests`; test strength → layer 4 `mutation`; a
secret committed in the diff → layer 1 `intake`. Without a usable `verify` record nothing is
dropped for this reason.

The `not checked` header line lists the items whose layer did not settle them. The items and
their layers: `committed secrets` (layer 1), `build, lint, types, static security rules`
(layer 2), `test runs` (layer 3), `test strength` (layer 4). Without a usable record every
item is listed (`committed secrets, build, lint, types, static security rules, test runs,
test strength`); with a record, the items of each of layers 1-4 whose status is not `pass` or
`fail` (for example `skipped` or `inconclusive`); `none` when all four are `pass` or `fail`.
Committed secrets are never reported by the roles, so this line is the only place that says
whether anything looked for them.

## `report.md`

The first lines, in this order, one `key: value` per line:

```
status: complete | incomplete | failed
round: 1 | 2
previous: <run folder> | none
tier: green | yellow | red (<reason>)
engine: <engine>
model: <model given to subagents>
effort: <value> | none
head: <fixed head SHA>
base: <base branch> @ <merge base SHA>
uncommitted changes: yes | no
sources run: <list>
sources failed: <list> | none
sources off: <list> | none
parts missing: <part (install: <command>)>, ... | none
cross review: yes | no cross review | not called for
intent check: run | skipped: no acceptance criteria | skipped: no intent and no acceptance criteria | skipped: re-review
candidates not verified: <N>
not checked: <items> | none
checker: <last line of check_findings.py> | not run
```

- `sources run`: every source that was started, including those that then failed.
- `sources failed`: the started sources that failed, each with its reason.
- `sources off`: sources this tier calls for that the settings switched off, else `none`.
  `candidates-file` is never listed here (no tier calls for it).
- `cross review`: exactly one of the three values; `not called for` in green and yellow; in
  red `no cross review` whenever the Codex review did not succeed, including when the
  settings switched it off (status then `incomplete`).

Then these sections:

1. `## Acceptance criteria`: one row per criterion: criterion, verdict (`met`, `not met`,
   `cannot tell`), code location, confirmed by the verifier (yes / no / not verified).
   `cannot tell` and an unconfirmed `not met` are listed under "not shown to be met".
   Absent when the intent check did not run.
2. `## Findings`: by severity (high, medium, low): id, `path:line`, claim, evidence, source,
   repro and its self-checked result (`failed as claimed`, `did not fail`, `not run`), and the
   merge-base check of stage 9.6 (`did not fail`, `not run`; an intent row: `not run`).
   "none" when there are no findings.
3. Re-review only: `## Resolved` (previous id, evidence) and `## Not rechecked` (previous id,
   why).
4. `## Notes`: worktree used for uncommitted changes, sources that failed and why, base used by
   the built-in security review when it differs from the base branch.

`status`:
- `complete`: every source that the tier and settings call for ran, every needed part is
  present, every candidate was verified or dropped with a reason, the checker accepted
  `findings.json`.
- `incomplete`: `findings.json` exists, but a source failed, a needed part is missing, the
  cross review is absent in red, candidates were not verified, or a previous finding was not
  rechecked.
- `failed`: no `findings.json` (every source failed, or the checker rejected the file twice).
