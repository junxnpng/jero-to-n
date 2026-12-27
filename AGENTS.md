# Working rules

[한국어](AGENTS.ko.md)

Read the document that fits before you act. They are the rules; this file only points to them.

| When | Read |
|---|---|
| Starting a job | [docs/workflow.md](docs/workflow.md) |
| Setting done criteria, or before calling work done | [docs/verification.md](docs/verification.md) |
| Choosing how to check something | [docs/verification-methods.md](docs/verification-methods.md) |
| Choosing, adding or cleaning up skills | [docs/skills.md](docs/skills.md) |
| Using a machine or running an experiment | [personal/environment.md](personal/environment.md) |
| Changing a document in `docs/` | [docs/README.md](docs/README.md) |

Always:

- One agent plans, builds and tests. A new agent without that context reviews the result before delivery.
  Only low-risk work may skip the review, and the report says so.
- A done criterion without evidence is "not checked", never a pass.
- Do what cannot be undone, or what others will see, only when the user ordered or allowed it.
- The user does every merge.
- Never write passwords, keys or tokens into this repository.
- Report to the user in Korean.
- Write documents in English. For those the user has to read, make a Korean version too (`<name>.ko.md`) and change both
  together.
