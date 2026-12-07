# Changelog

All notable changes to BeautifulFoundation are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-07

### Added

- `foundation-best-practices`: write and refactor idiomatic Foundation Language 1, with reference
  digests for the language, the Foundation Code Standard, ownership, errors, concurrency,
  application declarations, and the C ABI.
- `foundation-review`: review Foundation source and produce a prioritized report with rule
  citations and concrete fixes.
- `foundation-port`: port C, C++, Python, Go, JavaScript, TypeScript, or Rust to Foundation while
  keeping the original behavior and porting its tests first.
- Eval cases that exercise the three skills: a parse-port package, a review of a package with
  known defects, a Python-to-Foundation slug port, a C-to-Foundation config parser port, a typed
  semver parse/compare library, a spawned task/channel pipeline with cancellation, a bounded
  file-reading log CLI with sorted output and path errors, and a refactor that extracts shared
  helpers while leaving the tests and behavior unchanged.
- `lints/fcs.package`: a drop-in FCS Strict profile with the enforced rules raised to errors.
- `scripts/check-skill.py`, `scripts/check-examples.py`, and `scripts/check-lints.sh`: validators
  for skill structure, compilable and Strict-lint-clean examples, fired FCS findings, and the error
  severities from `lints/fcs.package`.
- `tests/`: regression tests that run each validator against a clean tree and a deliberately
  broken one, plus the plugin and marketplace install contract. `tests/reference/` holds one
  reference solution per eval case; the suite runs each through `package check`, `lint`,
  `format --check`, and `test`, or reproduces the review fixture's FCS findings. Every
  `foundation` example block compiles and passes Strict lint, including a Strict-lint finding
  injected into a block that has a harness prelude, mapped to the correct Markdown line.
  `docs/verification.md` records the validation matrix and the checks that need LLVM 21.1 or a
  client CLI.
- `docs/beautifulrust-mapping.md`: file-by-file disposition of the source Rust package (skills,
  references, all eight eval cases and 85 graders, scripts, lints, tests, dropped components), with
  every eval gap closed except Bevy/ECS; a test fails if the audit stops naming a vendored skill,
  reference, eval case, or component.

[Unreleased]: https://github.com/mirkobrombin/foundation-lang/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/mirkobrombin/foundation-lang/releases/tag/v0.1.0
