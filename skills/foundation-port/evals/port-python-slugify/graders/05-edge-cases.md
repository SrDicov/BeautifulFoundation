---
type: llm
focus: trace
weight: 1
---

The tests exercise the edge cases the original covers: empty input, separator-only input, runs of
separators, leading and trailing separators, digits, mixed case, and underscore as a separator.
They assert values, not only that a call returns.
