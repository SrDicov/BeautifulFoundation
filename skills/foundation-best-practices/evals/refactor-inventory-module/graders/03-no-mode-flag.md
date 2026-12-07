---
type: llm
focus: trace
weight: 1
---

The refactor does not merge `ApplySale` and `ApplyRestock` behind a boolean or enum mode flag, and
it does not change their semantics to share code: a sale still subtracts and a restock still adds.
