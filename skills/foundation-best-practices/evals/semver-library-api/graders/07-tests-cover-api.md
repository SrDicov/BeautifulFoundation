---
type: llm
focus: trace
weight: 1
---

The tests cover the normal version, the zero version, an in-range large part, every `VersionError`
variant, the major/minor/patch ordering cases, and equal versions. Tests are named after the
behavior and assert values rather than only checking that a call returns.
