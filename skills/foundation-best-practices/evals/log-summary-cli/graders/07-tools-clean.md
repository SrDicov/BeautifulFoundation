---
type: llm
focus: trace
weight: 1
---

The final report shows foundationc package check, foundationc lint (Strict), format --check, and
foundationc test passing, or states exactly which finding remains and why. The package declares
`fcs strict`, uses `std.fs`, `std.text`, and `std.format` from the standard library, adds no
dependency, and does not use `unsafe` or a dropped Result.
