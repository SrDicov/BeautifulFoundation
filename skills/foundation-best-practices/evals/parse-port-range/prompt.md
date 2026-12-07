---
tags: [foundation-best-practices, foundation, result, testing]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Create a small Foundation package named `example.ports` in the current directory. It needs one
function, `parsePort`, that takes a `String` and returns `Result<i32, PortError>`.

- An empty or whitespace-only string is `PortError.Missing`.
- A non-numeric string is `PortError.NotNumeric`.
- A numeric value below 1 or above 65535 is `PortError.OutOfRange(value i32)`.
- A value in range succeeds with `.Ok(port)`.

Do not panic for bad input. Add tests named after the behavior, with one test for the success case
and one for each error variant. Use the Foundation standard library; do not add dependencies.
Write `foundation.package` and the source under `src/`. Run `foundationc package resolve .` once to
write `foundation.lock`, then run `foundationc package check`, `foundationc lint`, and
`foundationc test` and fix every finding before reporting. The package is a library, so it has no
`main`.
