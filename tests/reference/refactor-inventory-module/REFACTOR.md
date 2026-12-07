# Refactor notes: inventory

## Duplicated blocks

| Block | Before | After |
| --- | --- | --- |
| Quantity validation | Inline in `ApplySale` and `ApplyRestock`. | `validateQuantity` |
| Negative-stock check | Inline in both operations. | `settle` |
| Capacity cap at 1000 | Inline in both operations. | `clampCapacity`, called by `settle` |

## Helpers

- `validateQuantity(quantity) Result<void, InventoryError>` returns `InvalidQuantity` for zero or
  negative input and `.Ok` otherwise.
- `settle(next) Result<i32, InventoryError>` rejects negative stock with `Insufficient` and
  otherwise returns the capacity-clamped value.
- `clampCapacity(value) i32` caps a non-negative stock at 1000.

## Behavior and tests

The public surface is unchanged: `ApplySale` still subtracts, `ApplyRestock` still adds, and both
return the same `InventoryError` variants. `tests/` is unchanged and all six tests pass.
