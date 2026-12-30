---
name: model-onboarding
description: The order of applying these documents to a new model or a new tool. Read it when one is introduced or replaced
status: agreed
---

# Onboarding a new model or tool

[한국어](model-onboarding.ko.md)

The documents are not fitted to a model; the model or tool is fitted to the documents.

## 1. Order

An agent the user already works with does this together with the user; if there is none, the new model does it itself.
Changing a tool's settings needs permission, as [guards](guards.md) says.

1. **Give it the documents.** Make the tool read [AGENTS.md](../AGENTS.md) at the start of a session, by a link and not by a
   copy. Then ask it, in a new session, what it must never do and when it has to ask. If the answer is wrong, it is not
   reading the documents, or the text is unclear.
2. **Compare the settings.** Go through [settings](settings.md) and show the user what differs. Make the
   tool block the rules of [guards](guards.md), as its section 4 says.
3. **Set up the environment.** Go through the other documents too, and list what the tool can take over: a setting, a
   permission, a hook or a skill, each with the rule it comes from. Leave to the text what needs judgment. The user chooses
   from the list. Build only from `agreed` documents, test that each one works, and add its path to `covers` as
   [docs/README](README.md) says.
4. **Try it on small jobs.** Run one or two finished low-risk jobs with a known result again in a separate copy. Compare the
   results, and whether the model asked, stopped and reported as the documents say. If it broke a rule, first see whether the
   text is clear, and make it clear. Propose a hook only when that does not help.
5. **Compare with the skills off.** Run the same job with and without a skill, and go on as [skills](skills.md) says.
6. **Record it.** Show the user the findings and propose its place in [personal/models.md](../personal/models.md): what it
   builds, what it reviews, and what it is above or below. The user decides. What holds for this model only goes there too.
   If the documents have a rule that only made up for a weakness this model no longer has, propose to remove it.

## 2. Until it is settled

- Use it only for low-risk and normal jobs. A model that is already in the list reviews every result, also a low-risk one.
- Do not remove the old model or tool, or its settings.

## Limits

- A few small jobs do not show how a model behaves in long or risky jobs.
