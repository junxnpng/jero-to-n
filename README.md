# jero-to-n

[한국어](README.ko.md)

How I work with coding agents, written so that it stays the same when the model or the tool changes.

Models and tools change often, and so does everything built for them: settings, hooks, skills. What I expect from an agent
changes little. That part is in `docs/`. A new model reads it first and sets up its own environment from it.

```text
docs/  →  a new model reads it  →  it sets up settings, hooks and skills  →  daily work, starting from AGENTS.md
(stays)                            (made again for each model or tool)
```

To start with a new model or tool, tell it: "Read `README.md` and follow `docs/new-model.md`."

## Structure

```text
jero-to-n/
├── AGENTS.md                     entry point, loaded in every session
├── README.md                     this page
├── docs/                         how I work, for any model or tool
│   ├── workflow.md               from here to chief.md: read while working
│   ├── guards.md
│   ├── communication.md
│   ├── verification.md
│   ├── review.md
│   ├── verification-methods.md
│   ├── history.md
│   ├── git.md
│   ├── layers.md
│   ├── experiment.md
│   ├── scripts.md
│   ├── chief.md
│   ├── new-model.md              from here to README.md: read when setting up
│   ├── settings.md
│   ├── skills.md
│   ├── README.md
│   └── example.md                copy it to start a new document
├── personal/                     only for me, only now
│   ├── models.md
│   ├── environment.md
│   ├── people.md
│   └── allowed.local.md          what I allowed on which machine; not committed
├── scripts/                      sets up what docs/ asks for
│   ├── install-chief.sh
│   └── test-install-chief.sh
└── history/                      log of requests, decisions and results
    └── log.md                    not committed
```

The Korean versions (`<name>.ko.md`) are left out here.

| Path | Role | When it changes |
|---|---|---|
| [AGENTS.md](AGENTS.md) | The entry point for daily work. Loaded in every session: what always holds, and which document to read when | When a rule or a document is added or dropped |
| [docs/](docs/README.md) | The original of how I work, for any model or tool. Settings, hooks and skills are made from it | When my way of working changes |
| [personal/](personal/) | What is true only for me and only now: machines, models, people and blogs I follow. Korean only | When a machine or a model changes |
| [scripts/](scripts/) | Scripts that set up what `docs/` asks for, each for one tool. `install-chief.sh` adds the `chief` command for Claude Code to `~/.zshrc` or `~/.bashrc` | When a tool changes |
| `history/` | The log of requests, decisions and results. It stays on the machine and is never committed | At every exchange |

`<name>.ko.md` is the Korean version of `<name>.md`, for me to read. Agents read the English one.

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
| [history](docs/history.md) | What to add to the log and when |
| [git](docs/git.md) | Branches, commits and PRs, up to the merge |
| [layers](docs/layers.md) | What is personal, what is a company's, and where each may be pushed |
| [experiment](docs/experiment.md) | How to run an experiment on a machine, and what to keep |
| [scripts](docs/scripts.md) | How to write, test and first run a script that changes something |
| [chief](docs/chief.md) | How one session hands out several jobs and reports |

### Read when setting up

| Document | What it decides |
|---|---|
| [new-model](docs/new-model.md) | The order of starting with a new model or tool. Start here |
| [settings](docs/settings.md) | The settings every tool should share |
| [skills](docs/skills.md) | Which skill to use when, and what becomes a skill |
| [docs/README](docs/README.md) | What the documents are for, and how to write one |

### Personal

| File | Content |
|---|---|
| [models](personal/models.md) | Which model builds and which one reviews |
| [environment](personal/environment.md) | My machines and experiments |
| [people](personal/people.md) | The people and blogs I follow |

The `status` at the top of a document in `docs/` says whether I have agreed to it or it is still a draft.

Earlier work is on other branches: `main-before-clean` (the jflow designs) and `main-before-concept` (settings, skills, the
first jflow and jflow3).
