---
type: llm
focus: trace
weight: 1
---

The file is read with `std.fs` and a bounded limit, not with unbounded input. An unreadable path
prints a message that names the offending path and returns a nonzero status; it does not panic.
