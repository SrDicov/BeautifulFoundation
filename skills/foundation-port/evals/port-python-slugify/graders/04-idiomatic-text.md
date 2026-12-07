---
type: llm
focus: trace
weight: 1
---

The port uses `std.text` for length and byte access and a `std.text.Builder` to assemble the
result, rather than `unsafe`, raw pointers, manual byte arrays, or repeated `+` concatenation.
ASCII classification and lowercasing are explicit and deterministic.
