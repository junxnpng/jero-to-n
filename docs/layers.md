---
name: layers
description: What belongs in this personal repository and what belongs in a company's, and where each may be pushed. Read it before a push, a fork or a PR, and before adding a rule or moving one between repositories
status: draft
---

# Personal and company layers

[한국어](layers.ko.md)

This decides where a rule, a skill or a setting is kept, so that personal and company material stay separate.

## 1. Two layers

| Layer | Where | What it holds |
|---|---|---|
| Personal | This repository | Rules that would still hold at another company, with another model or tool |
| Company | A repository inside the company | A copy of the personal layer, and next to it the company's own rules, skills and settings |

- Copies go one way, from the personal to the company layer. The copy records the commit it came from.
- Do not edit the copy. A change that holds everywhere is made in this repository and copied again.
- Company files are kept in their own folder and carry a mark in their name, so that a new copy never overwrites them.
- Where the layers conflict, the company's rule holds for the company's work. It may add to [guards](guards.md), but it
  lifts nothing there: what guards forbids stays forbidden, and what guards puts under permission still needs the user's
  own permission.
- Before copying, look at a dry run. If the copy would delete files, stop and ask.

## 2. What never comes into this repository

- Names of the company, its teams, products, repositories, machines and internal addresses.
- Work results, documents and data of the company.
- Rules that make sense only there, such as how its issue tracker is used.

If a rule came out of company work, write down only the general part, in new words. If nothing is left without the names, it
belongs in the company layer.

## 3. Where to push

Look at the address of the remote, not at the name of the repository or the remote.

| Address | Push |
|---|---|
| The company's original repository | Never. An exception needs the user's order for that push |
| The user's own fork inside the company | Allowed for the job's own branch, as [git](git.md) says |
| Any repository outside the company, also the user's own | Not from a company machine: no push, fork or PR. Keep the commits local and tell the user |

Which machines are company machines, and which addresses are inside the company, is written in the company layer, not here. If
it cannot be told, do not push; ask the user. If the user says the machine is not a company machine, keep that answer the way
section 2 of [guards](guards.md) keeps the one for `sudo`, with `not a company machine` in place of `sudo`, and do not ask
again there.

## Limits

- A search for known names does not find every trace of company material. The user looks before anything is made public.
