# Working rules

[한국어](AGENTS.ko.md)

Read the document that fits before you act. They are the rules; this file only points to them.

| When | Read |
|---|---|
| Starting a job | [docs/workflow.md](docs/workflow.md) |
| The user started this session as the chief. Never when another agent started it | [docs/chief.md](docs/chief.md) |
| Setting done criteria, or before calling work done | [docs/verification.md](docs/verification.md) |
| Choosing how to check something | [docs/verification-methods.md](docs/verification-methods.md) |
| A message arrives, a step ends, or listing what is unfinished | [docs/history.md](docs/history.md) |
| Committing, or acting on anything outside the job's own files | [docs/guards.md](docs/guards.md) |
| Changing a git repository, or opening a PR | [docs/git.md](docs/git.md) |
| Choosing a model for work or review | [personal/models.md](personal/models.md) |
| Choosing, adding or cleaning up skills | [docs/skills.md](docs/skills.md) |
| Running a test that takes time or an experiment | [docs/experiment.md](docs/experiment.md) |
| Choosing a machine | [personal/environment.md](personal/environment.md) |
| Setting up a tool or a machine | [docs/settings.md](docs/settings.md) |
| Changing a document in `docs/` | [docs/README.md](docs/README.md) |

Always:

- One agent plans, builds and tests. A new agent without that context, on a higher model, reviews the result
  before delivery. Only low-risk work may skip the review, and the report says so.
- At every exchange with the user, and when a step of a job ends, add one line to the history log. It is `history/log.md` in
  this repository, next to this file. If this file was reached through a link, follow the link to find the repository. Use
  that file from every project. Never commit it.
- A done criterion without evidence is "not checked", never a pass.
- Do what cannot be undone, or what others will see, only when the user ordered or allowed it.
- One PR has one commit. Work that needs several commits is planned as several PRs from the start.
- The user does every merge.
- Never write passwords, keys or tokens into this repository.
- Report to the user in Korean.
- Write documents in English. For those the user has to read, make a Korean version too (`<name>.ko.md`) and change both
  together.
