# The `ws` command

Exit codes: 0 done, 2 usage or no config, 3 refused by a check, 4 not allowed for this
identity, 5 fingerprint or SHA stale.

Identity: a session with a marker acts as its role; a session whose id is in the config's
`operators`, or a shell without `CLAUDE_CODE_SESSION_ID`, is an operator (chief rights);
any other session may only read. The working folder never gives an identity.

Chief and operator:
- `ws plan add <id> --goal G --done D.. --paths K:GLOB.. --risk normal|high [--deps P..]
  [--repo URL --base REF] [--order N] [--plan-model fable --why high-risk|unclear-deps|no-verification]
  [--rehearsal --work-root DIR] [--hold] [--legacy] [--allow-overlap PLAN WHY]`
- `ws task add <task> --plan P --type T [--role R] [--doc FILE] [--parent T] ...`
- `ws answer <qid> --value V --source <board id> [--head SHA]` (pr-go and no-cross: the board
  line must be the user's, name the qid and carry exactly one `<qid>=<value>` marker equal to
  `--value`; pr-go: `--head` must equal the question's head and the current HEAD)
- `ws release <task|plan>` (blocked -> the state before; hold -> off; legacy is refused),
  `ws cancel <task|plan>`, `ws close <plan> --why W`
- `ws stop <task>` (finds the attempt's short `id` by `sessionId` in `claude agents --json --all`,
  runs `claude stop <id>`; reason operator, or failure when the session is not listed, the stop
  fails, or it answers "No session matching" even with rc 0),
  `ws relaunch <task> [--model M]` (back to registered; the old attempt may no longer write;
  the delivery script launches a new attempt)
- `ws event add --task T --ev pr-event|merged|wake [--file F] [--text X]`
- `ws import-legacy <json>`, `ws gpt-window set <model> <effort> --evidence <window text>`
- `ws effect resolve <fid> --outcome done|not-done --evidence E`

Task sessions: `ws inbox`, `ws handled <eid>`, `ws reconcile --dirty none|keep|reverify|discard`,
`ws checkpoint --evidence <path>`, `ws wait --reason R`, `ws request review [--rejected-high N
--rebuttal F]`, `ws request question --to user|chief --file F`, `ws effect begin --what
push|pr-create|rig --ref R` (one open effect per task, kind and ref; pr-create needs the
user's GO for the current request and HEAD equal to the approved head), `ws effect done <fid>
--evidence E` (only by the attempt that began it), `ws pr-open --pr N`, `ws done`.
Every session command works only for the task's current attempt (exit 4 after a relaunch)
and not for a closed, cancelled or held task (exit 3); a `manual` task on hold may still use
the session commands, but never `ws effect begin`.
`ws inbox` shows every event not yet handled or dropped, again on each call. Without a marker
it first recovers this session id's own current attempt (filling a missing ack or state and
the marker, with the attempt's n); otherwise it attaches only to a launch the delivery script
recorded for this folder that names exactly this full session id (sid), once.
`ws pr-open` is keyed by the PR GO approval: running it again for the same approval must
name the same PR and fills only a missing state line.
PR GO (answer, expiry, wake, `effect begin --what pr-create`, `pr-open`) compares repo, base
SHA and head with the values now; any change expires the question and asks for a new review
(or escalates when the new target has no checkpoint). `ws answer` run again with the same
input finishes a half-written answer; other input is refused and the stored answer shown.

Review sessions: `ws result --verdict pass|fix --open-high N --file out/review.md`.

Anyone (read): `ws status [--json]` (without --json, runs `status.py` next to `ws` when it
exists), `ws show <task|plan>`, `ws check`, `ws flow`, `ws whoami`.
