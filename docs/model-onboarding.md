---
name: model-onboarding
description: How to try a new model with these documents and settle what it is used for. Read it when a model is introduced or replaced
status: agreed
---

# Onboarding a new model

[한국어](model-onboarding.ko.md)

The documents are not fitted to a model; the model is fitted to the documents.

## 1. Order

An agent the user already works with does this together with the user; if there is none, the new model does it itself.

1. **Set up its tool.** Follow [SETUP](../SETUP.md). If the tool is set up already, run its checks again with the new model,
   because another model may read the same text differently. A wrong answer means that it is not reading the documents, or
   that the text is unclear.
2. **Try it on small jobs.** Run one or two finished low-risk jobs with a known result again in a separate copy. Compare the
   results, and whether the model asked, stopped and reported as the documents say. If it broke a rule, first see whether the
   text is clear, and make it clear. Propose a hook only when that does not help.
3. **Compare with the skills off.** Run the same job with and without a skill, and go on as [skills](skills.md) says.
4. **Record it.** Show the user the findings and propose its place in [personal/models.md](../personal/models.md): what it
   builds, what it reviews, and what it is above or below. The user decides. What holds for this model only goes there too.
   If the documents have a rule that only made up for a weakness this model no longer has, propose to remove it.

## 2. Until it is settled

- Use it only for low-risk and normal jobs. A model that is already in the list reviews every result, also a low-risk one.
- Do not remove the old model or tool, or its settings.

## Limits

- A few small jobs do not show how a model behaves in long or risky jobs.
