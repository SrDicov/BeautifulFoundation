---
type: llm
focus: trace
weight: 1
---

`Parse` rejects empty input, a version with fewer or more than three parts, an empty part, a
non-numeric part, a negative part, and an `i32` overflow, each with the matching `Err` variant. No
bad input calls `panic`.
