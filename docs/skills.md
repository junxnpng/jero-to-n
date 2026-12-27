---
name: skills
description: Which skill to use at which stage, and what becomes a skill. Read it when choosing, adding or cleaning up skills
status: draft
---

# Skills

[한국어](skills.ko.md)

This decides which skill serves each stage of the [workflow](workflow.md), and what does and does not become a skill. The
documents say what to keep to; a skill says how to do something.

## 1. Skills for each stage

| Stage | Skill | When |
|---|---|---|
| Handing over | `spec-interview` | There is too much to decide for one round of questions |
| Work: research | `web-research` | Sources have to be checked and the evidence kept in a file |
| Work: writing | `writing-doc` | English technical documents. It loads `technical-writing` and `unslop` itself |
| Work: slides | `making-slides` | It leads the other four (`outlining-talks`, `drawing-diagrams`, `building-decks`, `reviewing-slides`) |
| Work: bugs | `tdd` | A bug for which a failing test is easy to write first |
| Verifying: the builder | `jverify-run` | A committed Go change. For other languages follow [verification](verification.md) |
| Verifying: a fresh session | `jreview` | A code change of normal or high risk |
| Learning | `correct` | The same mistake repeats |

`jreview-*` and the other `jverify-*` skills are parts that those two call. They are rarely chosen directly.

## 2. What becomes a skill

- The same procedure was repeated three times or more, and its order or completeness matters.
- It needs something that text alone cannot give, such as a script or a template.

Do not make one for what the model does well unasked. A rule that always holds goes in a document, not a skill.

## 3. How to write one

- Use the `SKILL.md` format, which several tools read. If it needs a feature that only one tool has, say what to do without it.
- Keep the original in one place and link it into each tool. Keep no copies.
- Point to the rules in other documents instead of repeating them.
- When a new model comes out, see whether the result is the same with the skill off. If it is, delete the skill.

## 4. To add and clean up

| To do | Reason |
|---|---|
| Make `final-check` | Verification by a fresh session for any language and kind of work. `jreview` looks at code diffs only |
| Make `experiment` | So that the baseline, conditions, repeats, raw output and environment are never left out |
| Bring `jverify-basics` in line with `verification` | The same rules are in two places |

## Limits

- Nothing guarantees that a model picks the right skill by itself. When one must be used, name it.

## Open questions

- Whether to merge `jverify-*` and `jreview-*` into fewer skills. Decide from what they actually caught.
