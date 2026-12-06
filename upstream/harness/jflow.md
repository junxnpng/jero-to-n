# harness/jflow
from: B
date: 2026-12-06
source: 9ba94b7
base: none
tree: d2200cc9027b07ba8b7a051dc278f4f14d3ac1a47d5d853580b867ef83c4cd59
## Change
New feature folder `harness/jflow` (agents, hooks, `files/jflow/`, the jflow part of
`settings.json`), copied from `jun-harness/claude/`. One code change, in
`hooks/jflow_hooklib.py`: the jflow folder is looked up at `../jflow` beside `hooks/` (A's
layout, unchanged behaviour), else at `../files/jflow` (the feature folder). Without it, an
installed hook that resolves through its link into `harness/jflow/hooks/` gets a `LIB`
that does not exist, `run()` turns the import error into exit 0, and every jflow gate is
silently off. `README.md` gives the command that writes a per-machine
`~/.config/jflow/config.json` (no GPT keys, own `slots.claude`) in place of a machine
variant of `config.json`.
## Check
`bash harness/jflow/tests/run.sh`: from a folder of links to `hooks/`, `jflow_hooklib`
finds `lib/`, `bin/jflow`, `docs/md-format.md` and imports `jflowledger`; with a test
`JFLOW_CONFIG` and a session marker, `jflow_guard.py` exits 2 on a write outside the work
folder and on the ledger, 0 inside. With the old `jflow_hooklib.py` the first check fails.
