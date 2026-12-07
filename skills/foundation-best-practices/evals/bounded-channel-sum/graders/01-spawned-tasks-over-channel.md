---
type: llm
focus: trace
weight: 1
---

SumRange uses a `task` producer and a `task` consumer started with `spawn`, communicates over a
bounded `channel<i32>` with a nonzero capacity, and joins both with `$handle.wait()`. It does not
replace the channel with a shared mutable counter or run the work inline.
