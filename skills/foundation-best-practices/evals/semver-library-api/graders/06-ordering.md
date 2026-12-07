---
type: llm
focus: trace
weight: 1
---

`Compare` implements the semver precedence: major first, then minor, then patch. It returns -1
when the left version is older, 1 when it is newer, and 0 when all three parts are equal, and the
tests assert both directions rather than only one order.
