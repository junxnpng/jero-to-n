#!/usr/bin/env python3
"""UserPromptSubmit hook of the jflow structure: chief only.

Sessions without a marker, and sessions whose marker is not chief's, exit 0 at once (before
the ledger library is imported), print nothing and write nothing.

For chief it prints, to stdout (Claude adds the stdout of a UserPromptSubmit hook that exits
0 to the prompt context): `jflow: N unread chief item(s):` and one line for every unread
item of the chief mailbox (no cap, so each id is in the context), and a line that no
`jflow await` is armed for this session when none is. With no unread item and an await
armed it prints nothing. Read only: no ledger line, no marker change.
"""
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
try:
    import jflow_hooklib as H  # noqa: E402
except Exception:  # noqa: BLE001 - fail open: without the helper nothing is the structure
    H = None


def main():
    g = H.gate(need_marker=True)
    if g is None:
        return 0
    data, _c, m = g
    if m.get("role") != "chief":
        return 0
    L = H.lib()
    cfg = H.config()
    st = L.load(cfg)
    unread = L.chief_unread(st)
    out = []
    if unread:
        out.append(f"jflow: {len(unread)} unread chief item(s):")
        out += [f"- {L.chief_item_text(st, it)}" for it in unread]
        out.append(f"jflow: handle each, then `{H.JFLOW_BIN} handled <id> [--note N]`.")
    if not L.await_live(cfg, data.get("session_id")):
        out.append(f"jflow: no await is armed for this session: run `{H.JFLOW_BIN} await` as a "
                   "background command.")
    if out:
        print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(H.run(main, "jflow_prompt") if H is not None else 0)
