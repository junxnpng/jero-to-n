---
paths:
  - "**/*.sh"
  - "**/*.bash"
  - "**/*.py"
---
# Writing and verifying scripts

Applies to scripts that change files, settings, links or remote state.

## Before writing
- Know how to undo it: a backup, a git commit to return to, or a dry run that shows the change.
- Prefer a target path passed as an argument over a path baked into the script.
  Read settings and secrets from config files or environment variables; never hard-code them.

## Writing
- Bash: `set -euo pipefail`, quote every expansion, `mktemp -d` plus a cleanup trap.
- A trap removes only what this run created. If the path already exists at start, refuse.
- Offer `--dry-run` (show what would change, change nothing) and, where it fits,
  `--check` (verify the current state, change nothing). Make the dry run the default
  or the first thing in the usage text.
- Before deleting or overwriting, check the path: absolute, not `/`, not a home folder,
  inside the expected root, not a symlink unless that is the point. Print what will go.
- Refuse rather than guess: unknown items, name clashes, odd encodings, missing lists.
- Kill processes by pid after checking the command line, never with `pkill -f`.

## Verifying, in this order
1. Static checks: `shellcheck -x -S style` with 0 findings; Python passes its linters.
2. Automated tests: the repo's own test command. New behaviour gets a test that
   fails on the old code; a fixed bug gets a test that reproduces it.
3. `--dry-run` on the real inputs; read the output before going further.
4. Run for real on a test path (throwaway clone, test home, temp folder), then `--check`.
5. Only then run on the real target, then `--check` again.

A test that lets an agent or script act on its own runs against shims or a sandbox:
fake docker, kill/pkill, systemctl, tmux, ssh/rsync, gh and curl, and only targets
processes the test itself started. Never point it at real processes, containers or
hosts on a shared machine.

## Running scripts you did not write
- Read the whole script (and what it sources or calls) before running it.
- Run untrusted or downloaded code from its own directory with paths as arguments;
  for Python use `python -I`.

## Review
- A script that is hard to undo (deletes, rewrites history, swaps live settings, pushes)
  gets a review in a fresh session that did not write it, with the diff and the test
  output, before its first real run.
- Record what ran: command, target, result, and where the log is.

## Real home and real copies
- Until the cut-over is approved, scripts touch only test homes and test copies:
  never the real `~/.claude`, `~/.codex`, `~/.agents`, or the real vault copy.
  Point them at test paths with arguments or environment variables.
