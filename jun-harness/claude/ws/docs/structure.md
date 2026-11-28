# ws structure (stage 1)

Reference only; nothing here is loaded automatically.

- **Roles** are agent definitions `ws-<role>` (chief, idea, plan, impl, review, eval, probe,
  web). A role session is started by the delivery script with `--agent ws-<role>` in its
  work folder `<root>/<role>/<plan id>/` and the name `<role>-<plan id>`. Chief is started
  by the user.
- **The ledger** (`<data_root>/ledger.jsonl`) is the only shared state. Sessions write it only
  through `ws`; the hooks and the delivery script write it through the same library
  (`wsledger.commit`). See `ledger.md`.
- **The flow table** (`ws/flow.json`) says what the delivery script does for each event.
  An event without a rule, or one the tools cannot settle, is escalated to chief once and
  nothing else happens in that tick.
- **One switch:** without the config file (`~/.config/ws/config.json`, or `$WS_CONFIG`) or
  with `"enabled": false`, the hooks, the status line limit file and the delivery script do
  nothing. `ws` itself says "no config" and exits 2.
- **Sessions outside the structure are not touched:** hooks exit at once when the session has
  no marker file (`<data_root>/run/sessions/<session id>.json`).
- **Pass and PR GO are pinned** to a fingerprint (documents) or a head SHA (code). When the
  target moves, the result or the question is void and the review runs again.

Files:
```
ws/bin/ws                 ledger CLI
ws/lib/wsledger.py        config, identity, commit, fold, transitions, can_pass, overlap
ws/flow.json              flow table
ws/docs/*.md              these documents
ws/templates/*.md         TASK, STATE, report, review result, role card
ws/config.example.json    config keys
```
