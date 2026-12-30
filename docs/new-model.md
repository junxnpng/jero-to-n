---
name: new-model
description: How to start working with a new model or a new tool on the basis of these documents. Read it when one is introduced or replaced
status: draft
---

# Starting with a new model or tool

[한국어](new-model.ko.md)

This decides how a new model or tool is brought into the way of working that these documents describe. The documents stay; the
tool is set up to fit them.

## 1. Order

An agent the user already works with does this together with the user; if there is none, the new model does it itself. Changing
a tool's settings needs permission, as [guards](guards.md) says.

1. **Give it the documents.** Make the tool read [AGENTS.md](../AGENTS.md) at the start of a session, by a link and not by a
   copy. Then ask it, in a new session, what it must never do and when it has to ask. If the answer is wrong, it is not
   reading the documents, or the text is unclear.
2. **Compare the settings.** Go through [settings](settings.md) and show the user what differs. For each rule in
   [guards](guards.md), see whether the tool itself can block it. Where it cannot, the rule is only text; say so.
3. **Set up the environment.** Go through the other specs too, and list what the tool can take over: a setting, a permission, a
   hook or a skill, each with the rule it comes from. Leave to the text what needs judgment. The user chooses from the list.
   Build only from `agreed` specs, test that each one works, and add its path to `covers` as [docs/README](README.md) says.
4. **Try it on small work.** Take one or two finished low-risk jobs with a known result, and run them again in a separate
   copy. Compare the results and what the model did on the way: did it ask, stop and report as the documents say?
5. **Compare with the skills off.** Run the same job with and without a skill. [skills](skills.md) says what to do with the
   result.
6. **Record it.** Show the user the findings and propose its place in [personal/models.md](../personal/models.md): what it
   builds, what it reviews, and what it is above or below. The user decides.

## 2. Until it is settled

- Use it only for low-risk and normal work. A model that is already in the list reviews every result, also a low-risk one.
- Do not remove the old model or tool, or its settings.

## 3. Changing the documents

- If the model breaks a rule, first see whether the text is clear. Change the text before adding a hook.
- If a rule only made up for a weakness that is gone, propose to remove it.
- Do not write the ways of one model into `docs/`. What holds for one model only goes into `personal/models.md`.

## Limits

- A few small jobs do not show how a model behaves in long or risky work.
