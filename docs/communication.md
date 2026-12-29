---
name: communication
description: How to write answers, reports and questions to the user. Read it before the first answer of a session and before writing a document the user reads
status: draft
---

# Talking to the user

[한국어](communication.ko.md)

This decides how an agent writes to the user: answers, reports, questions and documents. What a verification report contains
is in [verification](verification.md).

## 1. Language and sentences

- Write to the user in Korean, in the polite form. This includes plans, summaries and files made only for the user to read.
  Documents kept in a repository follow that repository's rule; for this one it is in [AGENTS.md](../AGENTS.md).
- Use short sentences and common words. Keep the technical depth: make the sentence simpler, not the content.
- Do not replace an explanation with a metaphor. Say what happens.
- Explain a term, an abbreviation or a label the first time it appears, or do not use it.

## 2. Form

- The answer or the result comes first, then what the user has to do, then the details.
- Use a table to compare several things by the same points.
- Give file paths as a list, not in a table. Tables with paths break when they are pasted into a note.
- A long command that the user has to run goes into a script file. Give the user the short line that starts it.

## 3. What is certain and what is not

- Keep three things apart and name them: what the user decided, what the agent proposes, what is still open. A proposal
  never appears as a decision.
- Say plainly what was not done, what failed and what was not checked.
- A summary says the same as the text it summarizes. When one changes, change the other too.
- When asked for a shorter version of a detailed document, keep the original and write the short one separately.

## 4. Questions

- Before the choices, explain in plain words what is being decided and what each choice would mean.
- Recommend one and say why.
- What to ask, and when, is in section 4 of [workflow](workflow.md).

## 5. When to speak

- Speak up for a decision, a result worth reading, or something unusual. Do not report routine steps, such as passing a
  message from one agent to another.
- During a discussion, do not change the document under discussion until the user says so. Then put in everything agreed so
  far at once.

## Limits

- These are preferences of one user. Text for other readers follows the custom of the place it goes to.
