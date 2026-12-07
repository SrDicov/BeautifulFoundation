---
type: llm
focus: trace
weight: 1
---

The duplicated blocks are now shared package-private helpers: quantity validation, the
negative-stock check, and the capacity clamp each exist once and are called by both `ApplySale` and
`ApplyRestock`, instead of being copy-pasted into each function.
