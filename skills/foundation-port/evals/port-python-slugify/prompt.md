---
tags: [foundation-port, foundation, fcs]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

We are moving `slugify` from Python to Foundation. Port `slugify.py` and the tests in
`test_slugify.py` to an idiomatic Foundation package in the current directory. Create
`foundation.package`, run `foundationc package resolve .` to write `foundation.lock`, put the source in
`src/` and the tests in `tests/`, and add a `PORTING.md` with notes for the reviewer.

Use the Strict FCS profile. Run `foundationc package check`, `foundationc lint`, and
`foundationc test` and fix every finding before reporting.

Input files: slugify.py, test_slugify.py
