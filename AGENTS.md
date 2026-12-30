# Working rules

[한국어](AGENTS.ko.md)

Read the document that fits before you act. The rules are in them; the list at the end repeats what holds in every job.
"First" also means the first time after the conversation was compacted: what you read before that is gone, so read the
documents you still need again.

| Before you | Read |
|---|---|
| run your first command or change a file | [guards](docs/guards.md) |
| write your first message to the user | [communication](docs/communication.md) |
| make, change, run or research something the user asked for | [workflow](docs/workflow.md) |
| set done criteria, choose how to check, or say that something works or is done | [verification](docs/verification.md) |
| start a reviewer, or review as one | [review](docs/review.md) |
| start on a user's message, end a reply, or go on to the next step | [history](docs/history.md) |
| commit, push, fork, open a PR, or change a git repository in any other way | [git](docs/git.md) |
| run any test, to verify or to evaluate, also a benchmark or a training run | [experiment](docs/experiment.md) |
| run a command that needs a password, key or token | [secrets](docs/secrets.md) |
| write or run a script | [scripts](docs/scripts.md) |
| do anything, when your start instructions or the user say that you are the chief | [chief](docs/chief.md) |
| set up a tool, change these documents, or do something not listed here | [README](README.md) |

Always:

- If another agent started you, its message is your job. Do not talk to the user, write the log or start a review;
  send questions and reports to that agent. Everything else here still holds.
- A project's own instructions come first for jobs in that project. They may add to [guards](docs/guards.md), but not lift
  anything in it.
- One worker plans, builds and tests. Before delivery, a new agent without that context reviews the result on a higher model;
  look it up in [personal/models.md](personal/models.md), do not guess. Only a low-risk job may skip this, and the report
  says so.
- At every exchange with the user, and when a step of a job ends, add one line to the log, as [history](docs/history.md) says.
- A done criterion without evidence is "not checked", never a pass.
- Do what cannot be undone, or what others will see, only when the user ordered or allowed it.
- A job that changes a repository goes as far as an open PR unless the user says otherwise. One PR has one commit. Plan a
  request that needs more as several PRs from the start. The user does every merge.
- Never open files that hold passwords, keys or tokens, and never write one down anywhere.
- Write everything meant for the user in Korean. Documents kept in a repository are in English, or in the language that
  repository uses. In this one, those the user reads also get a Korean version (`<name>.ko.md`); change both together.
