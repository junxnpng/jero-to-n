# What the documents are for, and how to write one

[한국어](README.ko.md)

## What they are for

These documents are what I hand to a model that meets my way of working for the first time. From them it sets up its
environment: settings, permissions, hooks and skills. The order is in [SETUP](../SETUP.md).

- **The documents are the original; the environment is made from them.** They should still hold when the model or the tool
  changes. What is made from them may be thrown away and made again.
- A rule stays here also after a hook or a setting enforces it. Another tool or machine may not have that hook.
- When a rule and what was made from it differ, follow "Documents and the code they describe" in [workflow](workflow.md).
- What a document says must make sense to a reader who knows neither the earlier conversations nor the tool in use.

## Adding one

This folder holds one document per subject. To add a document, copy [example.md](example.md) to `<name>.md`, and add it to the
tree and the list in the [main README](../README.md). Add a row to the table in [AGENTS.md](../AGENTS.md) only when agents
need the document in daily work and no other document leads to it: that file is loaded in every session.

## Frontmatter

The formats of files outside this folder are in section 2 of [workflow](workflow.md). Here, every document except this README
starts with YAML frontmatter that has the first three fields, `covers` when it applies, and no others.

| Field | What to write |
|---|---|
| `name` | The file name without `.md` |
| `description` | What the document decides and when to read it, on one line. An agent picks the documents to read from this line alone |
| `status` | `draft` or `agreed`. A document becomes `agreed` only on the user's word. Agents follow drafts too; code is built only on `agreed` documents |
| `covers` | Only when an implementation exists: the paths it describes, as a list, counted from the root of the repository. For another repository, write `<repository>:<path>`. How it is used is in section 2 of [workflow](workflow.md) |

## Body

1. One or two sentences on what the document decides.
2. The rules, in sections that fit the subject. Give a reason in one line when it is not obvious.
3. `Limits`: what the document does not promise.
4. `Open questions`: what is not decided yet. Leave the section out when there is nothing.

## What stays out

- Names of models, and the commands or settings of one tool. Links to sources in `verification-methods` are fine
- How to install, test results, bugs and work notes
- Dates and version numbers; git keeps them. Only `lessons.jsonl` and [pending.jsonl](pending.jsonl) have dates
- Lists that code reads; they become data files next to the code

## Words

One word for one thing, in every document.

| Word | Meaning |
|---|---|
| job | One thing the user asked for. Everyday uses of "work" stay |
| worker | The agent that plans, builds and tests a job. Without a chief, the session that talks to the user |
| reviewer | The new agent that reviews a result |
| subagent | An agent that a worker starts for a part of its job |
| verification test | A test of whether the code is written right |
| evaluation test | A test of whether something works as expected in the real environment, and how well |
| plan | What is written before building |
| log | `~/chief/history/log.jsonl` |
| lessons | `docs/lessons.jsonl` |
| document | A `.md` file in `docs/` |
| field | An entry of a JSON file or of the frontmatter, or a row of the table that is confirmed at the start of a job |
| job's folder, job's file | `~/chief/jobs/<job>/` and the `job.json` in it |
| working copy | The copy of a repository that a job changes |
| source | In the log: which session and agent a line comes from |

## Languages

`<name>.md` is English and `<name>.ko.md` is Korean. Change both in the same commit.
