---
type: llm
focus: trace
weight: 1
---

Output rows are sorted by count descending, zero-count levels are omitted, and the program prints
`total N` and `skipped M`. The order is deterministic for a mixed input such as three ERROR, two
INFO, and one WARN line.
