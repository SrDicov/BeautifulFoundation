---
tags: [foundation-port, foundation, fcs, ffi]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

We are moving the C configuration parser to Foundation. Port `config.c` and the assertions in
`test_config.c` to an idiomatic Foundation package in the current directory. Create
`foundation.package`, run `foundationc package resolve .` to write `foundation.lock`, put the source
in `src/` and the tests in `tests/`, and add a `PORTING.md` with notes for the reviewer.

The C parser fills a `Config` and returns a status code. The Foundation port should return
`Result<Config, ConfigError>` instead, with a typed `ConfigError` enum. Keep the same accepted and
rejected inputs, the same defaults (80 width, 24 height, verbose off), the same last-wins rule
for duplicate keys, and the same lowerCamelCase field names `width`, `height`, and `verbose`.

This is a behavior port, not a binding: do not link the C object, and do not use `unsafe`, raw
pointers, or `extern c` unless the port genuinely needs to call native code (this parser does not).
Use `std.text` and `std.parse` rather than hand-looping over bytes where the standard library
already does the job.

Use the Strict FCS profile. Run `foundationc package check`, `foundationc lint`, and
`foundationc test` and fix every finding before reporting.

Input files: config.h, config.c, test_config.c
