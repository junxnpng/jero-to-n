# jflow (the session structure)

The feature folder of jflow in the new layout. What jflow is and how it runs:
`files/jflow/README.md` (from the company repository; its section 4 describes that
repository's `link.sh` and `tools/jflow_rollback.sh`, which are not here; on and off in this
repository are below).

| Part | Installed as |
|---|---|
| `agents/jflow-*.md` (8 role cards) | `~/.claude/agents/<file>` |
| `hooks/jflow_*.py` (guard, session, stop, stopfail, prompt, and the shared `jflow_hooklib.py`) | `~/.claude/hooks/<file>` |
| `settings.json` (the hook entries: the third `PreToolUse` item and the `SessionStart`, `Stop`, `UserPromptSubmit`, `StopFailure` arrays) | merged into `~/.claude/settings.json` after `harness/core` |
| `files/jflow/` (ledger tool, library, delivery script, flow table, docs, templates, `config.json`) | `~/.claude/jflow` |
| `tests/run.sh` | not installed |

Install: name `harness/jflow` after `harness/core` in `~/.config/jero-to-n/features.list`
(list order decides the order of the merged hook arrays), then `scripts/install.sh --apply
--link`.

`hooks/jflow_hooklib.py` finds the jflow folder beside `hooks/`: `../jflow` when it exists
(the company repository's layout), else `../files/jflow` (this feature folder, which is where
an installed hook resolves to through its link).

## Per-machine config

jflow stays off until a config exists: with no config (or `"enabled"` not `true`) the hooks
exit at once, the delivery tick writes nothing, the status line writes no limits file and
`jflow` says "no config". jflow reads `$JFLOW_CONFIG`, else `~/.config/jflow/config.json`.
That file is per machine and is not in this repository. Write it as a real file (not a link)
from `files/jflow/config.json`, without the GPT keys on a machine that runs no GPT review
(this Mac), and with this machine's number of Claude slots (this Mac: 6; the server file has
10):

```
mkdir -p ~/.config/jflow
python3 - files/jflow/config.json ~/.config/jflow/config.json 6 <<'PY'
import json, os, sys
src, dst, slots = sys.argv[1], sys.argv[2], int(sys.argv[3])
if os.path.lexists(dst):
    sys.exit(f"{dst} exists; move it away first")
c = json.load(open(src))
for k in ("codex_bin", "gpt_root", "gpt_session", "gpt_models"):
    c.pop(k, None)
c["slots"].pop("gpt", None)
c["slots"]["claude"] = slots
with open(dst, "w") as f:
    json.dump(c, f, indent=2)
    f.write("\n")
PY
```

Run it from this folder. Without the GPT keys no GPT review runs: each one fails before it
starts and the flow table turns it into a Claude review (normal risk), or decides the request
on the Claude review alone (high risk). On a machine with Codex, keep the GPT keys (copy the
file and change `slots.claude` only).

- On: write the config as above, then add the crontab line of `files/jflow/README.md`
  (section 3) by hand. Try jflow with `JFLOW_CONFIG` set to a test config first.
- Off: remove the crontab line and move `~/.config/jflow/config.json` away.
- The `web` role writes to `~/ai-vault`, as on the server. On this Mac that is a link made
  by hand to the vault folder (`ln -s <vault> ~/ai-vault`), so the vault's name stays out of
  this repository.
- Not ready on macOS yet: `proc_alive` in `files/jflow/bin/deliver.py` and `_is_await` in
  `files/jflow/bin/jflow` read `/proc`, so on macOS every process counts as gone. A session
  may then be resumed while it still runs, a finished review session is never stopped, and a
  second `jflow await` does not replace the first.

## Tests

`tests/run.sh` (run by `scripts/test.sh`): from a folder of links to `hooks/` (as install
makes them), `jflow_hooklib` finds `lib/`, `bin/jflow` and `docs/md-format.md` and imports
the ledger library; with a test config and a session marker, `jflow_guard.py` blocks a write
outside the work folder and to the ledger, and lets one inside through.
`HOOKS=~/.claude/hooks tests/run.sh` runs the same checks against an installed hooks folder.
The jflow test suite of the company repository (`files/jflow/README.md` section 5) is not
here.
