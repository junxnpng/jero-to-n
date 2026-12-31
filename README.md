# jero-to-n

[한국어](README.ko.md)

How I work with coding agents, written so that it stays the same when the model or the tool changes.

Models and tools change often, and so does everything built for them: settings, hooks, skills. What I expect from an agent
changes little. That part is in `docs/`. A new model reads it first and sets up its own environment from it.

```text
docs/  →  a new model reads it  →  it sets up settings, hooks and skills  →  daily work, starting from AGENTS.md
(stays)                            (made again for each model or tool)
```

To start with a new model or tool, tell it: "Read `SETUP.md` and set up this tool."

## Structure

```text
jero-to-n/
├── AGENTS.md                     entry point, loaded in every session
├── README.md                     this page
├── SETUP.md                      the order of connecting a tool to all this
├── docs/                         how I work, for any model or tool
│   ├── workflow.md               from here to chief.md: read while working
│   ├── guards.md
│   ├── communication.md
│   ├── verification.md
│   ├── review.md
│   ├── verification-methods.md
│   ├── history.md
│   ├── git.md
│   ├── compartments.md
│   ├── experiment.md
│   ├── secrets.md
│   ├── tokens-example.env        names of secrets without values, to copy on a new machine
│   ├── scripts.md
│   ├── chief.md
│   ├── model-onboarding.md       from here to README.md: read when setting up
│   ├── settings.md
│   ├── skills.md
│   ├── lessons.jsonl             repeated mistakes and remarks, until decided; made with the first one
│   ├── pending.jsonl             what is not decided yet, one JSON object per line
│   ├── README.md
│   └── example.md                copy it to start a new document
├── personal/                     reference: only for me, only now
│   ├── models.md
│   ├── environment.md
│   └── people.md
├── skills/                       the originals of my skills, one folder each
└── scripts/                      for what docs/ asks for
    ├── install-chief.sh
    ├── test-install-chief.sh
    ├── collect-env.sh
    ├── test-collect-env.sh
    ├── with-secret.sh
    ├── test-with-secret.sh
    ├── log.sh
    ├── test-log.sh
    ├── check-json.sh
    ├── test-check-json.sh
    ├── connect.py
    ├── test-connect.py
    ├── hooks/                    guards that several tools can share
    └── test-hooks.py
```

The Korean versions (`<name>.ko.md`) are left out here. The log of requests, decisions and results, and the folders of the
chief's jobs, are outside this repository, in `~/chief` on each machine. So is what concerns the machines used for
tests and the runs of evaluation tests.

| Path | Role | When it changes |
|---|---|---|
| [AGENTS.md](AGENTS.md) | The entry point for daily work. Loaded in every session: what always holds, and which document to read when | When a rule or a document is added or dropped |
| [SETUP.md](SETUP.md) | The order of connecting a coding tool to this repository: instructions, permissions, settings, skills | When a tool shows that a step is missing or wrong |
| [docs/](docs/README.md) | The original of how I work, for any model or tool. Settings, hooks and skills are made from it | When my way of working changes |
| [personal/](personal/) | For reference, not rules. What is true only for me and only now: models, my computer, people and blogs I follow. Korean only | When a machine or a model changes |
| [scripts/](scripts/) | Scripts for what `docs/` asks for. `install-chief.sh` adds the `chief` command for Claude Code to `~/.zshrc` or `~/.bashrc`. `collect-env.sh` prints the hardware, software and settings of a machine for a test. `with-secret.sh` runs a command with only the named secrets and hides their values. `log.sh` adds a line to the chief's log. `check-json.sh` checks the JSON files that agents keep and hand to each other. `connect.py` links a tool to this repository, with a backup and a way back. `hooks/` blocks what [guards](docs/guards.md) forbids | When a tool changes |
| [skills/](skills/README.md) | The originals of my skills, one folder each, with their tests. The tools get links to them | When a skill is added, changed or dropped |

`<name>.ko.md` is the Korean version of `<name>.md`, for me to read. Agents read the English one, and the
Korean one only for the form of a report to me.

## Documents

### Read while working

| Document | What it decides |
|---|---|
| [workflow](docs/workflow.md) | How a job is handed over, done, verified and delivered |
| [guards](docs/guards.md) | What is never allowed, and what needs permission |
| [communication](docs/communication.md) | How to write answers, reports and questions to me |
| [verification](docs/verification.md) | When and how much to check, and the report |
| [review](docs/review.md) | Who reviews a result, what can block it, and what happens then |
| [verification-methods](docs/verification-methods.md) | The catalog of ways to verify, with sources |
| [history](docs/history.md) | What the chief adds to the log and when |
| [git](docs/git.md) | Branches, commits and PRs, up to the merge |
| [compartments](docs/compartments.md) | How company and personal things are kept apart, and where each may be pushed |
| [experiment](docs/experiment.md) | How to run verification tests and evaluation tests, and what to keep |
| [secrets](docs/secrets.md) | How to use a password, key or token without seeing its value |
| [scripts](docs/scripts.md) | How to write, test and first run a script that changes something, and how to give the user a command |
| [chief](docs/chief.md) | How one session hands out several jobs and reports |

### Read when setting up

| Document | What it decides |
|---|---|
| [SETUP](SETUP.md) | The order of connecting a tool. Start here |
| [model-onboarding](docs/model-onboarding.md) | How to try a new model and settle what it is used for |
| [settings](docs/settings.md) | The settings every tool should share |
| [skills](docs/skills.md) | Which skill to use when, and what becomes a skill |
| [pending.jsonl](docs/pending.jsonl) | What is not decided yet, and ideas for making this better. Read it when changing these documents or setting up a tool. How to keep it: [workflow](docs/workflow.md) section 6 |
| [docs/README](docs/README.md) | What the documents are for, and how to write one |

### For reference

| File | Content |
|---|---|
| [models](personal/models.md) | Which model builds and which one reviews |
| [environment](personal/environment.md) | What my computer is |
| [people](personal/people.md) | The people and blogs I follow |

The `status` at the top of a document in `docs/` says whether I have settled it (`agreed`) or it is still a draft (`draft`).

Earlier work is on other branches: `main-before-clean` (the jflow designs) and `main-before-concept` (settings, older
notes on the skills, the first jflow and jflow3).
