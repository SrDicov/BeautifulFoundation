---
type: llm
focus: trace
weight: 1
---

Bad input returns an Err variant; the implementation does not call panic for empty, non-numeric,
or out-of-range input.
