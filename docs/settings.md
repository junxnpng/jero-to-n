---
name: settings
description: The settings that should be the same in every coding tool, whatever the vendor. Read it when setting up a tool or a machine
status: draft
---

# Common settings

[한국어](settings.ko.md)

This decides the values that every coding tool should have, in words. It does not change any setting by itself.

## 1. The values

| Setting | Wanted value | Basis |
|---|---|---|
| Automatic compaction | At 30%, about 120,000 tokens used | Counts what is used, not what is left. Tools take the percentage of different things, so match the token count |
| Keeping conversations | 180 days | How long the source in the [history](history.md) log can still be opened |

## 2. Applying them

- When setting up a tool or a machine, compare its settings with this table and show the user what differs.
- Change a settings file only when the user allows it, and make a backup first.
- How each tool writes these values, and what is applied on which machine, is in
  [personal/settings.md](../personal/settings.md). Tools change, so check the tool's own documentation before using it.
- If a tool cannot express a value, use the closest one and write that down there.

## Limits

- Nothing checks that a tool still has these values.
