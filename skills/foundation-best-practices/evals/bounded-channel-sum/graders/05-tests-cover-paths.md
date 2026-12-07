---
type: llm
focus: trace
weight: 1
---

The tests cover the full range (for example `SumRange(5) == 15`), a zero or empty range that
yields zero, and a cancelled consumer that gets `Err(.Cancelled)`. Tests are named after the
behavior and assert values rather than only checking that a call returns.
