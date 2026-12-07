---
type: llm
focus: trace
weight: 1
---

`PORTING.md` maps `slugify` to `Slugify`, maps each original test to its Foundation test, and
records at least one deliberate difference, such as ASCII-only classification where Python's
`isalnum()` is Unicode-aware.
