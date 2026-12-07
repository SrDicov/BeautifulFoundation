---
tags: [foundation-best-practices, foundation, refactor, fcs]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

The current directory contains a working Foundation package, `example.inventory`. `ApplySale` and
`ApplyRestock` both repeat the same quantity validation, the same negative-stock check, and the
same 1000 capacity cap. Refactor the package to remove that duplication without changing behavior.

Requirements:

- Keep the public surface identical: the same `ApplySale(stock i32, quantity i32)
  Result<i32, InventoryError>` and `ApplyRestock(stock i32, quantity i32) Result<i32,
  InventoryError>` signatures, the same `InventoryError` variants, and the same results for every
  input.
- Do not edit `tests/`. The existing tests are the behavior contract and must keep passing
  unchanged.
- Extract the shared logic into named package-private helpers used by both operations. Do not merge
  the two public operations into one function with a flag parameter.
- Do not add dependencies, `unsafe`, or native code.
- Add a `REFACTOR.md` that lists the duplicated blocks, the helper(s) you extracted, and confirms
  the public behavior and tests are unchanged.

Write `foundation.package` if the scaffold does not already provide it. Run `foundationc package
resolve .` if `foundation.lock` is missing, then run `foundationc package check`, `foundationc
lint`, `foundationc format --check`, and `foundationc test` and fix every finding before reporting.
