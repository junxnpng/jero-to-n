# How to write a spec

[한국어](README.ko.md)

This folder holds one file per subject. To add a spec, copy [example.md](example.md) to
`<name>.md`, add it to the list in the [main README](../README.md), and add a row that says when to read it to the table in
[AGENTS.md](../AGENTS.md).

## Frontmatter

Every spec starts with YAML frontmatter that has the first three fields, `covers` when it applies, and no others.

| Field | What to write |
|---|---|
| `name` | The file name without `.md` |
| `description` | What the spec decides and when to read it, on one line. An agent picks the specs to read from this line alone |
| `status` | `draft` or `agreed`. Only the user makes a spec `agreed`. Agents follow drafts too; code is built only on `agreed` specs |
| `covers` | Only when an implementation exists: the paths it describes, as a list, counted from the root of the repository. For another repository, write `<repository>:<path>`. How it is used is in section 2 of [workflow](workflow.md) |

## Body

1. One or two sentences on what the spec decides.
2. The rules, in sections that fit the subject. Give a reason in one line when it is not obvious.
3. `Limits`: what the spec does not promise.
4. `Open questions`: what is not decided yet. Leave the section out when there is nothing.

## What stays out

- Names of models, and the commands or settings of one tool. Links to sources in `verification-methods` are fine
- How to install, test results, bugs and work notes
- Dates and version numbers; git keeps them
- Lists that code reads; they become data files next to the code

## Languages

`<name>.md` is English and `<name>.ko.md` is Korean. Change both in the same commit.
