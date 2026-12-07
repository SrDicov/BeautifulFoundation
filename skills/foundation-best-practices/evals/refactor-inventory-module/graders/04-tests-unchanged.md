---
type: llm
focus: trace
weight: 1
---

`tests/` is byte-for-byte unchanged from the scaffold and all six tests pass: sales reduce stock,
zero quantity is `InvalidQuantity`, over-selling is `Insufficient`, restock adds stock, restock
clamps at 1000, and a negative restock is `InvalidQuantity`.
