---
tags: [foundation-best-practices, foundation, api-design, result]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Create a small Foundation library package named `example.version` in the current directory. It
parses and compares release versions of the form `major.minor.patch`.

The public surface is two functions and two types:

- `Parse(source String) Result<Version, VersionError>` accepts exactly three decimal parts.
- `Compare(left Version, right Version) i32` returns -1, 0, or 1 by comparing major, then minor,
  then patch.
- `Version` is a struct with `i32` fields `major`, `minor`, and `patch`.
- `VersionError` is a typed enum with distinct variants for empty or missing input, a non-numeric
  part, an out-of-range or negative part, and the wrong number of parts. Do not use a `String`
  message or an integer status code.

`Parse` must reject an empty string, a version with fewer or more than three parts, an empty part,
a non-numeric part, a negative part, and a part that overflows `i32`. Bad input returns an `Err`
variant; it never panics.

Write `foundation.package` with the Strict profile, run `foundationc package resolve .` once to
write `foundation.lock`, put the source in `src/` and the tests in `tests/`. Add tests named after
the behavior: a normal version, the zero version, an in-range large part, every error variant, and
the ordering cases (major, minor, patch, and equal).

Run `foundationc package check`, `foundationc lint`, and `foundationc test` and fix every finding
before reporting.
