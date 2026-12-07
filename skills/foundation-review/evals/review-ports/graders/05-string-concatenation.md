---
type: llm
focus: trace
weight: 1
---

The review flags the repeated `text += ...` construction and recommends `std.text.Builder` with
an explicit `Finish`/error path, or at least a clearer single construction.
