---
name: jreview
description: Reviews the current branch against a base branch in one call - runs jreview-find, then jreview-verify on the run folder find made - and prints the report. Use when asked to review a branch or diff with jreview.
---

# jreview

You only order other skills; their own `SKILL.md` says what each does. Never do their steps
yourself, never review code, write no file of your own. Needs the skills `jreview-find` and
`jreview-verify` installed beside this one, and `jreview-intent` when intent or criteria are
given. Run each shell command alone, without `;`, `&&`, `$(...)` or here-documents. Take the
deadline from one call: `python3 -c 'import time; print(int(time.time()) + 600)'`, and wait
for its output before step 2 (never call it in parallel with a skill).

1. Arguments: base branch = the first word that is not an option or its value (default
   `main`); `--settings <file>` (model and effort of the subagents); `--previous <run
   folder>` (a re-review of that earlier run: for verify only). Text after
   `intent:` or `criteria:` is the intent and the acceptance criteria (text or file paths),
   passed on unchanged in step 4. `<opts>` = `--deadline <the number that call printed>` (the time
   limit of the whole run, fixed; never compute it yourself), then `--settings <file as an
   absolute path>` when given.
2. Call the Skill tool with skill `jreview-find` and args `<base> <opts>`. Follow its steps to
   the end of its message, then come back here. If the Skill tool has no such skill, say
   "jreview needs jreview-find and jreview-verify: install.sh --apply jreview-find
   jreview-verify" and stop.
3. `<run>` = the run folder find printed, as an absolute path. Stop, with find's message as the
   result, when find printed no run folder (it stopped before making one) or
   `<run>/find-status.txt` does not start with `find: ok`: say "not verified: <its line>".
   Zero candidates is no reason to stop: verify then writes a report that says `none`.
4. Only when intent or criteria were given: call the Skill tool with skill `jreview-intent`
   and args `--run <run> <opts>`, then the `intent: ...` and `criteria: ...` text as given.
   Follow its steps to the end, then come back here. No such skill: say "intent not checked:
   install.sh --apply jreview-intent" and go on. Its failure does not stop the review.
5. Call the Skill tool with skill `jreview-verify` and args `--run <run> <opts>`, plus
   `--previous <folder as an absolute path>` when given. Follow its
   steps to the end, then come back here. No such skill: the message of step 2, and stop.
6. Your last message replaces the messages of find, intent and verify; write it even if they
   already printed theirs. Start it with every note find printed (such as uncommitted changes
   not reviewed) and, when step 4 ran, the line of `<run>/intent-status.txt` (or "intent not
   checked"). Then copy word for word the lines of `<run>/report.md` before its `## Dropped` line (or "no report.md":
   verify stopped; give its reason), then the paths of `<run>/findings.json` and
   `<run>/report.md`, writing "(not written)" after each that does not exist. With `time limit:
   reached`, end with verify's time-limit line (never suggest verifying this folder again).
