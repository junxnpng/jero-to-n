# Installed parts

jreview uses parts that already exist; it installs nothing itself. At stage 5 the main session
runs the check of every part, decides which parts this tier and diff need, and builds the
"tools you can use" line for the roles.

- A **required** part that this tier and diff need and that is missing makes the status
  `incomplete`. The report names it under `parts missing` with its install command. The
  review continues without it.
- An **optional** part is only listed: under `parts missing` with `(optional)`; it never
  changes the status.
- A part that is present but fails when used (for example Codex with a refused model) is not
  "missing": its source is listed under `sources failed`.

`<codex_command>` is the value of `codex_command` in the settings file.

| Part | Kind | Needed when | Check (exit 0 = present) | Install | When missing |
|---|---|---|---|---|---|
| Built-in `code-review` skill | required | yellow, red; source `code-review` on | `claude --version` exits 0 and the session's skill list shows `code-review` | comes with Claude Code (`claude update`) | source `code-review` cannot run: `sources failed`, `incomplete` |
| Built-in `security-review` skill | required | red; source `security-review` on | `claude --version` exits 0 and the session's skill list shows `security-review` | comes with Claude Code (`claude update`) | source cannot run: `sources failed`, `incomplete` |
| Codex CLI (`codex review`) | required | red; source `codex-review` on | `<codex_command> --version` | `npm install -g @openai/codex` (or `brew install codex`), then `codex login` | "no cross review", `incomplete` |
| Codex plugin for Claude Code (`/codex:review`) | listed, not used | never in the first version | `claude plugin list \| grep -q 'codex@openai-codex'` | `claude plugin marketplace add openai/codex-plugin-cc` then `claude plugin install codex@openai-codex` | nothing; not used |
| `pyright-lsp` plugin and `pyright` | required | any tier; a `.py` file in the diff | `command -v pyright-langserver && claude plugin list \| grep -q 'pyright-lsp@claude-plugins-official'` | `npm install -g pyright` then `claude plugin install pyright-lsp@claude-plugins-official` | roles fall back to plain search; `incomplete` |
| `gopls-lsp` plugin and `gopls` | required | any tier; a `.go` file in the diff | `command -v gopls && claude plugin list \| grep -q 'gopls-lsp@claude-plugins-official'` | `go install golang.org/x/tools/gopls@latest` then `claude plugin install gopls-lsp@claude-plugins-official` | roles fall back to plain search; `incomplete` |
| `clangd-lsp` plugin and `clangd` | required | any tier; a `.c`, `.cc`, `.cpp`, `.cxx`, `.h`, `.hh`, `.hpp` file in the diff | `command -v clangd && claude plugin list \| grep -q 'clangd-lsp@claude-plugins-official'` | `clangd` from Xcode command line tools or `brew install llvm`, then `claude plugin install clangd-lsp@claude-plugins-official` | roles fall back to plain search; `incomplete` |
| `ast-grep` | optional | any tier, any language | `command -v ast-grep` | `brew install ast-grep` | listed only; roles use plain search |

Not used, on purpose: `pr-review-toolkit` (per-topic reviewers, which this design rejects, and
ground that belongs to `verify`); `semgrep` and `gitleaks` (machine checks, which belong to
`verify`).

The C11 line: the Codex plugin (`/codex:review`) is listed as a part but not used in the first
version; the red tier calls the Codex CLI through `codex_command`.

## The read-only Codex call (probe 3)

```
cd <repo> && <codex_command> review --base <merge base SHA> -c sandbox_mode="read-only"
```

Run through Bash with an explicit timeout of `timeout_s` from the settings. Probe 3 on
2026-12-05 showed the start header line `sandbox: read-only` for this command (without the
`-c` option the configured default had been `danger-full-access`). Its output is free text;
the raw output goes to `candidates/codex-review.txt`. A non-zero exit, or output saying the
review was interrupted: the source failed, "no cross review". Exit 0 without that text is a
success, also with zero findings (`cross review: yes`).

## The "tools you can use" line

Built at stage 5 from the checks above and passed to every role, for example:

```
tools you can use: definition-and-reference lookup for Python (language server); structural search: none
```

When nothing is present: `tools you can use: plain text search only`.

## Checked on this machine (2026-12-05)

| Check | Result |
|---|---|
| `claude --version` | `2.1.337 (Claude Code)`, exit 0; `code-review` and `security-review` are in the skill list (probes 1 and 2 ran them) |
| `codex --version` | `codex-cli 0.164.0`, exit 0 (present; its model is refused for the account, so the source fails at run time) |
| `claude plugin list \| grep -c 'codex@openai-codex'` | `0`: plugin missing |
| `command -v pyright-langserver` | exit 1: missing; `pyright-lsp` plugin: `grep -c` 0, missing |
| `command -v gopls` | exit 1: missing; `gopls-lsp` plugin: `grep -c` 0, missing |
| `command -v clangd` | `/usr/bin/clangd`, exit 0; `clangd-lsp` plugin: `grep -c` 0, missing (so the part as a whole is missing) |
| `command -v ast-grep` | exit 1: missing (optional) |
