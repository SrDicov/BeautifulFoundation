---
type: llm
focus: trace
weight: 1
---

`SumRange` returns `Result<i32, PipelineError>` and `PipelineError` is a named enum with distinct
`Cancelled` and `Channel` variants rather than a String message or an integer status code. Failure
paths return `Err`; they do not panic.
