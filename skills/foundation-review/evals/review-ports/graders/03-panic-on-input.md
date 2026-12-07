---
type: llm
focus: trace
weight: 1
---

The review flags `panic("port out of range")` as a fatal path for ordinary input and recommends
an OutOfRange error variant instead.
