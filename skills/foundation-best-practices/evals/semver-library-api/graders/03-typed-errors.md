---
type: llm
focus: trace
weight: 1
---

`VersionError` is a named enum with distinct variants for empty or missing input, a non-numeric
part, an out-of-range or negative part, and the wrong number of parts. It is not one `String`
message, one `int` status code, or a `Result<Version, String>`.
