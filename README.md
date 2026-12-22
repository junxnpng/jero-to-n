# jero-to-n

[한국어](README.ko.md)

The design of a personal harness for coding agents, written so that it holds with any model and any
agent tool. Its first part is jflow.

jflow takes a job (a code change or a piece of research) from a request to a reviewed result.
Separate agent sessions plan it, do it and review it, and every result is recorded in one ledger.

This repository holds the design only, no code yet. The design is meant to stay the same when the
model, the agent tool or its API changes.

`docs/specs/` has one file per part, added one at a time.
[docs/README.md](docs/README.md) says how to write one.

| Spec | What it holds |
|---|---|
| [jflow](docs/specs/jflow.md) | Roles, steps, verification, records, the API and what a new tool must pass. A draft, not agreed yet |

Earlier work is on other branches:

| Branch | What it holds |
|---|---|
| `main-before-concept` | `main` as it was before this restart: the settings, the skills, the first jflow and jflow3 |
| `from-zero-base` | The settings, hooks and jflow rebuilt from an empty tree |
| `jflow-any-engine` | The same, with the commands of each agent tool moved into its own file |
