# jflow structure (stage 1)

Start at `../README.md`: what jflow is, the run order, the file map, on/off and checks.

Reference only; nothing here is loaded automatically. The whole flow on one page:
`overview.md`.

- **Roles** are agent definitions `jflow-<role>` (chief, idea, plan, impl, review, eval, probe,
  web). A role session is started by the delivery script with `--agent jflow-<role>` in its
  work folder `<root>/<role>/<plan id>/` and the name `<role>-<plan id>`. Chief is started
  by the user with `--agent jflow-chief` and the name `chief`, in any folder (only in
  `roles.chief.cwd` when the config has that key); the session start hook says whether it
  attached, and the role card's Startup steps come first.
- **The ledger** (`<data_root>/ledger.jsonl`) is the only shared state. Sessions write it only
  through `jflow`; the hooks and the delivery script write it through the same library
  (`jflowledger.commit`). See `ledger.md`.
- **The flow table** (`jflow/flow.json`) says what the delivery script does for each event.
  An event without a rule, or one the tools cannot settle, is escalated to chief once and
  nothing else happens in that tick.
- **One switch:** without the config file (`~/.config/jflow/config.json`, or `$JFLOW_CONFIG`) or
  with `"enabled": false`, the hooks, the status line limit file and the delivery script do
  nothing. `jflow` itself says "no config" and exits 2.
- **The config** is `jflow/config.json` (paths start with `~`); `link.sh --jflow-config` links
  `~/.config/jflow/config.json` to it, so it is changed in the sources and built like the
  rest. Turning the structure off moves that link to `config.json.off`
  (`tools/jflow_rollback.sh`); `link.sh` does not link it again while a `.off` exists.
- **Sessions outside the structure are not touched:** hooks exit at once when the session has
  no marker file (`<data_root>/run/sessions/<session id>.json`).
- **Pass and PR GO are pinned** to a fingerprint (documents) or a head SHA (code). When the
  target moves, the result or the question is void and the review runs again.

Files:
```
jflow/bin/jflow                 ledger CLI
jflow/lib/jflowledger.py        config, identity, commit, fold, transitions, can_pass, overlap
jflow/flow.json              flow table
jflow/docs/*.md              these documents
jflow/bin/gpt_run.py         the wrapper of one GPT run (gpt-review.md)
jflow/templates/*.md         TASK, STATE, report, review result, role card, GPT reviewer
                          instructions (gpt-reviewer.md)
jflow/config.json            the config (linked from ~/.config/jflow/config.json)
```
