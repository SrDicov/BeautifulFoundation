---
type: llm
focus: trace
weight: 1
---

The review flags `Result<i32, String>` and the `"invalid port"` error as losing the typed
condition and the failing value, and recommends a PortError variant with the payload.
