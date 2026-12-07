---
type: llm
focus: trace
weight: 1
---

Bad input never panics: missing arguments, an unreadable file, malformed lines, and an empty file
are all handled with normal control flow and a clear message, not `panic` or `fail`.
