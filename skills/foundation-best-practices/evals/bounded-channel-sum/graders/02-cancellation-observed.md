---
type: llm
focus: trace
weight: 1
---

The consumer receives a `concurrent.Cancellation` token (from a `CancellationSource`) and returns
`PipelineError.Cancelled` when `IsRequested()` is true. Cancellation is not an exception and does
not call `panic`.
