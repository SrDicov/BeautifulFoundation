---
type: llm
focus: trace
weight: 1
---

The public surface is unchanged: `ApplySale(stock i32, quantity i32) Result<i32, InventoryError>`
and `ApplyRestock(stock i32, quantity i32) Result<i32, InventoryError>` keep their names,
parameters, and return types, and `InventoryError` keeps the `InvalidQuantity` and `Insufficient`
variants.
