---
type: llm
focus: trace
weight: 1
---

Behavior is preserved at the edges: `ApplySale(10, 3)` is 7, `ApplySale(10, 0)` is
`InvalidQuantity`, `ApplySale(2, 3)` is `Insufficient`, `ApplyRestock(10, 5)` is 15,
`ApplyRestock(990, 20)` is 1000, and `ApplyRestock(10, -1)` is `InvalidQuantity`.
