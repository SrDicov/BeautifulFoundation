---
type: llm
focus: trace
weight: 1
---

The rejected inputs match the C parser: unknown key, width 0, height 4097, non-numeric width,
verbose 2, missing `=`, empty key, and empty value all return an `Err` variant. Bad input never
calls `panic` or `fail`.
