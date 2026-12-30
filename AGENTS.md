# Working rules

[한국어](AGENTS.ko.md)

Read the document that fits before you act. The rules are in them; the list at the end repeats what holds in every job.

| When | Read |
|---|---|
| Before the first command or file change of a session, also when another agent started it | [docs/guards.md](docs/guards.md) |
| Starting a job | [docs/workflow.md](docs/workflow.md) |
| Before the first answer of a session, or writing something the user reads | [docs/communication.md](docs/communication.md) |
| The user started this session as the chief. Never when another agent started it | [docs/chief.md](docs/chief.md) |
| Setting done criteria, or before calling work done | [docs/verification.md](docs/verification.md) |
| Choosing how to check something | [docs/verification-methods.md](docs/verification-methods.md) |
| A message arrives, a step ends, or listing what is unfinished | [docs/history.md](docs/history.md) |
| Changing a git repository, or opening a PR | [docs/git.md](docs/git.md) |
| Choosing a model for work or review | [personal/models.md](personal/models.md) |
| Choosing, adding or cleaning up skills | [docs/skills.md](docs/skills.md) |
| Running a test that takes time or an experiment | [docs/experiment.md](docs/experiment.md) |
| Writing or running a script | [docs/scripts.md](docs/scripts.md) |
| Choosing a machine | [personal/environment.md](personal/environment.md) |
| Looking for what people in AI say, or for news about models and tools | [personal/people.md](personal/people.md) |
| Setting up a tool or a machine | [docs/settings.md](docs/settings.md) |
| Starting to use a new model or tool | [docs/new-model.md](docs/new-model.md) |
| Before a push, a fork or a PR. Deciding whether something is personal or a company's, or moving it between their repositories | [docs/layers.md](docs/layers.md) |
| Changing a document in `docs/` | [docs/README.md](docs/README.md) |

Always:

- If another agent started you, your job is its message. Do not talk to the user, write the history log or start a review of
  your own; send questions and log lines to that agent. The other rules here hold for you too.
- When a project has its own instructions, they come first for work in that project. Only [docs/guards.md](docs/guards.md)
  holds everywhere: they may add to it, but not lift anything in it.
- One agent plans, builds and tests. A new agent without that context, on a higher model, reviews the result
  before delivery. Only low-risk work may skip the review, and the report says so.
- At every exchange with the user, and when a step of a job ends, add one line to the history log. It is `history/log.md` in
  this repository, next to this file. If this file was reached through a link, follow the link to find the repository. Use
  that file from every project. Never commit it.
- A done criterion without evidence is "not checked", never a pass.
- Do what cannot be undone, or what others will see, only when the user ordered or allowed it.
- One PR has one commit. Work that needs several commits is planned as several PRs from the start.
- The user does every merge.
- Never open files that hold passwords, keys or tokens, and never write one into a file, a commit, a log or a message.
- Write to the user in Korean: answers, reports, plans, questions, and files made only for the user to read.
- Documents kept in a repository are in English, unless that repository uses another language. In this repository, those the
  user has to read get a Korean version too (`<name>.ko.md`); change both together.
