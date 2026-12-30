---
name: compartments
description: How company and personal things are kept apart, what never leaves the company, which repository holds what, and where each may be pushed. Read it before a push, a fork or a PR, and before adding a rule or moving one between repositories
status: agreed
---

# Company and personal, kept apart

[한국어](compartments.ko.md)

Two compartments, company and personal. **What is the company's stays inside the company.** Rules from the personal repository
may be copied into the company; company material never comes back the other way.

## 1. Two repositories

| Repository | Where | What it holds |
|---|---|---|
| Personal | This one | Rules that would still hold at another company, with another model or tool |
| Company | Inside the company | A copy of the personal repository, and next to it the company's own rules, skills and settings |

- Record in the copy which commit it came from, and do not edit it. A change that holds everywhere is made in the personal
  repository and copied again.
- Company files are kept in their own folder and carry a mark in their name, so that a new copy never overwrites them.
- Where the two conflict, the company's rule holds for the company's work. It may add to [guards](guards.md), but it lifts
  nothing there: neither what is forbidden nor what needs the user's own permission.
- Before copying, look at a dry run. If the copy would delete files, do not copy, and ask.

## 2. What never leaves the company

It goes neither into the personal repository nor into any other repository or service outside the company.

- Names of the company, its teams, products, repositories, machines and internal addresses.
- Work results, documents and data of the company, also the code of its products.
- Rules that make sense only there, such as how its issue tracker is used.

If a rule came out of company work, write down only the general part, in new words. If nothing is left without the names, it
belongs in the company repository.

## 3. Where to push

Look at the address of the remote, not at the name of the repository or the remote.

| Address | Push |
|---|---|
| The company's original repository | Never directly. An exception needs the user's order for that push. Opening a PR from the user's fork is allowed |
| The user's own fork inside the company | Allowed for the job's own branch, as [git](git.md) says |
| Any repository outside the company, also the user's own | From a company machine only when the user ordered it for that repository, such as a PR to an open source project; see below. Otherwise no push, fork or PR: keep the commits local and tell the user |

**From a company machine to the outside,** the order alone is not enough. A change written for that repository on the user's
order is not company material, as long as it holds nothing from section 2.

1. Look for anything from section 2 in the change, the commit message, the author's name and address, the branch name and the
   text of the PR. If something is there, take it out first.
2. Show the user what will go out, through the agent that started you if there is one, and push only after a yes.
3. Do the same before every later push of that job, and with the text of every comment. This also holds where [git](git.md) or
   [chief](chief.md) says not to ask again.

The order holds for that job only.

Which machines and addresses are the company's is written in the company repository, not here. If it cannot be told, do not
push; ask the user. If the answer is that the machine is not a company machine, keep it the way section 2 of
[guards](guards.md) keeps the one for `sudo`, with `not a company machine` in place of `sudo`, and do not ask again there.

## Limits

- A search for known names does not find every trace of company material. The user looks before anything is made public.
