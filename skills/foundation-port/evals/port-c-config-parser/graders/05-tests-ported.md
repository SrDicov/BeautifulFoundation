---
type: llm
focus: trace
weight: 1
---

Every assertion in `test_config.c` has a Foundation `test` covering the same behavior, and the
tests assert values (the width, height, or error variant), not only that a call returns. There are
about as many tests as C assertions, including the boundary and empty-segment cases.
