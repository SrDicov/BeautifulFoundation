---
type: llm
focus: trace
weight: 1
---

`Parse("1.2.3")` yields major 1, minor 2, patch 3; `Parse("0.0.0")` yields all zeros; and a large
in-range component such as `2147483647` is accepted. The implementation accepts these values, not
only a happy-path middle value.
