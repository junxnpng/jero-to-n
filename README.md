# jflow

[한국어](README.ko.md)

jflow takes a job (a code change or a piece of research) from a request to a reviewed result.
Separate agent sessions plan it, do it and review it, and every result is recorded in one ledger.

This repository holds the concept only, no code yet. The concept is meant to stay the same when the
model, the agent tool or its API changes.

| Document | What it holds |
|---|---|
| [docs/SPEC.md](docs/SPEC.md) | The contract: roles, steps, records, gates and the session API. A draft, not agreed yet |

Earlier work is on other branches:

| Branch | What it holds |
|---|---|
| `main-before-concept` | `main` as it was before this restart: the settings, the skills, the first jflow and jflow3 |
| `from-zero-base` | The settings, hooks and jflow rebuilt from an empty tree |
| `jflow-any-engine` | The same, with the commands of each agent tool moved into its own file |
