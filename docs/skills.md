---
name: skills
description: Which skill to use at which stage, and what becomes a skill. Read it when choosing, adding or cleaning up skills
status: agreed
covers:
  - skills/
---

# Skills

[한국어](skills.ko.md)

The documents say what to keep to; a skill says how to do something. The stages are those of the [workflow](workflow.md).

## 1. Skills for each stage

| Stage | Skill | When |
|---|---|---|
| Handing over | `spec-interview` | There is too much to decide for one round of questions |
| Doing: research | `web-research` | Sources have to be checked and the evidence kept in a file |
| Doing: writing | `writing-doc` | English technical documents. It builds on `technical-writing` and `unslop` |
| Doing: slides | `making-slides` | It leads the other four (`outlining-talks`, `drawing-diagrams`, `building-decks`, `reviewing-slides`) |
| Doing: bugs | `tdd` | A bug for which a failing test is easy to write first |
| Verifying: the worker | `jverify-run` | The code checks of a committed Go change |
| Verifying: the worker | `jreview` | A high-risk code change, before the review |
| Learning | `correct` | The user decided that a repeated mistake is to be fixed ([workflow](workflow.md) section 6) |

- [verification](verification.md) holds for every job. `jverify-run` only runs a part of its checks.
- `jreview` does not take the place of the review in [review](review.md). The worker runs it before that and puts its output
  under `already_run` in the request. A reviewer does not run it, because it starts other agents. Its step that sends the code
  to an outside service needs permission ([guards](guards.md) section 2).
- `jreview-*` and the other `jverify-*` skills are parts that those two call; they are rarely chosen directly.
- `spec-interview`, `tdd` and `correct` start only when the user calls them. Propose them by name.
- The originals are in [skills/](../skills/README.md), which also says what each one needs. If a skill is not linked into the
  tool you run in, do the step as the documents say and tell the user.

## 2. What becomes a skill

One of the two is enough:

- The same procedure was repeated three times or more, and its order or completeness matters.
- It needs something that text alone cannot give, such as a script or a template.

Do not make one for what the model does well unasked. A rule that always holds goes in a document, not a skill.

## 3. How to write one

- Use the `SKILL.md` format, which several tools read. If it needs a feature that only one tool has, say what to do
  without it.
- Keep the original in [skills/](../skills/README.md) and link it into each tool. Keep no copies.
- Add it to the table there. After every change to a skill, run `skills/tests/run.sh`.
- Point to the rules in other documents instead of repeating them.
- When a new model comes out, see whether the result is the same with the skill off. If so on every model still in use,
  propose to delete the skill. If only on the new one, keep it and note that in [personal/models.md](../personal/models.md).

## Limits

- Nothing guarantees that a model picks the right skill by itself. When one must be used, name it.

## Open questions

- Whether to merge `jverify-*` and `jreview-*` into fewer skills. Decide from what they actually caught.
