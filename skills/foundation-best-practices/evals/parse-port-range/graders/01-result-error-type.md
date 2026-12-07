---
type: llm
focus: trace
weight: 1
---

parsePort returns Result<i32, PortError>, and PortError is a named Foundation enum with a
distinct variant for missing, non-numeric, and out-of-range input rather than a String message.
