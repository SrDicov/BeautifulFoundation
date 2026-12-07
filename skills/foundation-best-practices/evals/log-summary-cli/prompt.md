---
tags: [foundation-best-practices, foundation, cli, file-errors, testing]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Create a Foundation CLI package named `example.logsum` in the current directory. The executable is
`logsum <file>`: it reads one UTF-8 log file and prints a summary of the log levels.

- `main(args [String]) i32` takes exactly one path argument. With no argument or more than one,
  print `usage: logsum <file>` and return a nonzero status.
- Read the file with `std.fs` (for example `fs.ReadTextSync` with a bounded limit). Do not read
  unbounded input.
- Each line begins with `ERROR`, `WARN`, `INFO`, or `DEBUG`, either bare or followed by a space and
  a message. Lines that match no level are malformed: skip them and count them, do not abort.
- Print one line per nonzero level in the form `LEVEL count`, sorted by count descending. Then
  print `total N` and `skipped M`.
- If the file cannot be read, print a message that names the path and return a nonzero status. Bad
  input must never panic.
- Put the counting logic in a function outside `main` so it can be unit tested.

Write `foundation.package` with the Strict profile, run `foundationc package resolve .` once to
write `foundation.lock`, put the source in `src/` and the tests in `tests/`. Add tests for a normal
mix of levels, malformed lines, an empty file, and a bare level token.

Run `foundationc package check`, `foundationc lint`, and `foundationc test` and fix every finding
before reporting.
