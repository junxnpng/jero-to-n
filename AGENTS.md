# Working rules

[한국어](AGENTS.ko.md)

Read the document that fits before you act. The rules are in them; the list at the end repeats what holds in every job.

| When | Read |
|---|---|
| Before the first command or file change | [guards](docs/guards.md) |
| Before the first answer to the user | [communication](docs/communication.md) |
| Starting a job | [workflow](docs/workflow.md) |
| Setting done criteria, checking, saying it is done | [verification](docs/verification.md) |
| Asking for a review, or being the reviewer | [review](docs/review.md) |
| A message arrives or a step ends | [history](docs/history.md) |
| Git: a change, commit, push, fork or PR | [git](docs/git.md) |
| A long test or an experiment | [experiment](docs/experiment.md) |
| Writing or running a script | [scripts](docs/scripts.md) |
| The user started you as the chief | [chief](docs/chief.md) |
| Setting up, changing these documents, anything else | [README](README.md) |

Always:

- If another agent started you, its message is your job. Do not talk to the user, write the history log or start a review;
  send questions and log lines to that agent. Everything else here still holds.
- A project's own instructions come first for work in that project. They may add to [guards](docs/guards.md), but not lift
  anything in it.
- One agent plans, builds and tests. Before delivery, a new agent without that context reviews the result on a higher model;
  look it up in [personal/models.md](personal/models.md), do not guess. Only low-risk work may skip this, and the report says so.
- At every exchange with the user, and when a step of a job ends, add one line to the log, as [history](docs/history.md) says.
- A done criterion without evidence is "not checked", never a pass.
- Do what cannot be undone, or what others will see, only when the user ordered or allowed it.
- One PR has one commit. Plan work that needs more as several PRs from the start. The user does every merge.
- Never open files that hold passwords, keys or tokens, and never write one down anywhere.
- Write everything meant for the user in Korean. Documents kept in a repository are in English, or in the language that
  repository uses. In this one, those the user reads also get a Korean version (`<name>.ko.md`); change both together.
