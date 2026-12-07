---
type: llm
focus: trace
weight: 1
---

The counting/aggregation logic lives in a function outside `main` (for example `Count(text)
Counts`) and is covered by tests for a level mix, malformed lines, an empty file, and a bare level
token. Tests assert the counts rather than only checking that the call returns.
