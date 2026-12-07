---
type: llm
focus: trace
weight: 1
---

The implementation accepts 1 and 65535 and rejects 0 and 65536. The tests exercise the boundary
values, not only a happy-path middle value.
