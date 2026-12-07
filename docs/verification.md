# Verification

What is checked in `BeautifulFoundation/`, how to run it, and what remains manual.

## Automated checks

Run from `BeautifulFoundation/`. Set `FOUNDATIONC` when `foundationc` is not on `PATH`.

| Command | Proves |
| --- | --- |
| `python3 scripts/check-skill.py .` | Skill frontmatter, body length, reference links and orphans, eval case and grader shape, changelog and manifest agreement. |
| `python3 scripts/check-examples.py . --lint` | Every `foundation` block in the skills and docs plus `examples/*.fn` compiles, and every block passes `foundationc lint --profile strict`. |
| `bash scripts/check-lints.sh` | Every `// expect:` marker fires, no unexpected finding appears, every recommended rule is exercised, and `lints/fcs.package` promotes those rules to errors. |
| `python3 -m unittest discover -s tests -v` | The validators catch a broken reference, a syntax error at the right Markdown line, a removed FCS marker, and a Strict-lint finding injected into a block that has a harness prelude; the plugin and marketplace manifests agree and their source paths resolve to the skills; each eval case runs a reference solution and checks the facts its graders depend on; the BeautifulRust mapping still names every vendored skill, reference, eval case, and component. |

## Last recorded result

```text
check-skill:    0 errors, 0 warnings
check-examples: 0 errors, 24 blocks compiled, 0 skipped (Strict lint clean)
check-lints:    15 expected findings fired; 9 recommended rules proven
                9 recommended rules promoted to error
unittest:       Ran 20 tests ... OK (14 compiler-backed tests skip without FOUNDATIONC)
ctest:          1070/1070 passed, 1 skipped (tooling.sdk.relocated)
```

Every `foundation` block now compiles and passes `foundationc lint --profile strict`. The port test
template is fenced as `text` because its names are placeholders, not a program; the MCP
state-machine excerpt is now the full updated machine. Eval reference solutions live in
`tests/reference/`: `parse-port-range` and `port-python-slugify` pass `package check`, `lint`,
`format --check`, and `test` (4 and 6 tests), `bounded-channel-sum` passes all four with 3 tests
over a spawned task/channel/cancellation pipeline, `semver-library-api` passes all four with 12
tests over a typed parse/compare API, `log-summary-cli` passes all four with 4 unit tests and its
built executable prints the sorted summary and handles missing paths, `refactor-inventory-module`
passes all four with 6 tests unchanged before and after the refactor, and `port-c-config-parser`
passes all four with 12 tests ported from the C assertions. `review-ports` reproduces `FCS2001` at
`src/main.fn:6,7,8` and `FCS4001` at `src/main.fn:46` with the source unchanged.

### Isolated eval reruns

Three extra reruns used a copy of the skills in `/tmp/fresh-skills` and were forbidden from reading
this repository, so they could not copy `tests/reference/`. All three passed:

- `parse-port-range`: `package check`, `lint`, `format --check` clean; `test` 4 passed. The result
  was an independent implementation, not the reference file.
- `port-python-slugify`: `package check`, `lint`, `format --check`, `imports --check` clean; `test`
  6 passed; no `unsafe` or raw pointers; `PORTING.md` maps all six original tests.
- `review-ports`: source unchanged; `lint` reports `FCS2001` at `src/main.fn:6,7,8` and `FCS4001`
  at `src/main.fn:46`; the report cites each finding's `file:line` and rule, marks the `bool` mode
  flag as design advice rather than an FCS finding, and states that package-private declarations
  need no docs.

The graders are `type: llm`, so these reruns were adjudicated against the grader text by hand, not
by an automated runner. `tests/test_evals.py` verifies the observable facts the graders depend on.
The five newer cases, `bounded-channel-sum`, `semver-library-api`, `log-summary-cli`,
`refactor-inventory-module`, and `port-c-config-parser`, were validated by running their reference
solutions through `package check`, `lint`, `format --check`, and `test` (3, 12, 4, 6, and 12 tests
passing). `log-summary-cli` was also built and run against a sample log (3 ERROR, 2 INFO, 1 WARN, 2
skipped), a missing path (exit 1, path in the message), and no argument (exit 2, usage).
`refactor-inventory-module` keeps `tests/` byte-for-byte unchanged across the refactor.

All five of those newer cases were then rerun in separate `opencode run` sessions. Each workspace
copied only the three skills into `.opencode/skills/`, deleted every `evals/` directory from that
copy, put `foundationc` on `PATH`, and did not contain this repository or `tests/reference/`. Each
case now has an independent solution that passed `package check`, `lint` (Strict),
`format --check`, and `test`:

- `log-summary-cli`: 4 tests. It printed `ERROR 3 / INFO 2 / WARN 1 / total 6 / skipped 2`, exited
  1 with the path in `cannot read file: nope.log`, and exited 2 with `usage: logsum <file>`.
- `refactor-inventory-module`: 6 tests, `tests/inventory_test.fn` at the same SHA-256, duplicated
  guards reduced from two to one each.
- `bounded-channel-sum`: 3 tests over `task`, `spawn`, a capacity-4 `channel<i32>`, a
  `concurrent.Cancellation`, and a cancelled test that returns the error instead of panicking.
- `semver-library-api`: 14 tests over `Parse`, `Compare`, four `VersionError` variants, and the
  major/minor/patch ordering cases.
- `port-c-config-parser`: 13 tests ported from the C assertions, `Parse` returning
  `Result<Config, ConfigError>`, lowercase `width`/`height`/`verbose` fields, defaults 80/24/off,
  last-wins duplicates, no `unsafe`, no `extern c`, and a `PORTING.md`. The first isolated run
  used UpperCamelCase fields and failed the field-name half of grader 02; the prompt and case now
  state the lowerCamelCase names, and the rerun passes. The C and Foundation sources were compared
  line by line for the accepted and rejected inputs.

The nested agent was not filesystem-sandboxed, but each workspace held only the stripped skill copy
and the task prompt never named this repository. These runs close the isolated-rerun gap for the
five newer cases; the three original isolated reruns above remain the evidence for `parse-port-range`,
`port-python-slugify`, and `review-ports`.

### BeautifulRust audit

[docs/beautifulrust-mapping.md](beautifulrust-mapping.md) records the file-by-file disposition of
the 196-file Rust package: the three skills, all six references, all eight eval cases and 85
graders, the scripts, the clippy config, the tests, and the parts dropped on purpose (the MCP
server, portable plugin manifest, assets, benchmarks, workflows). It closes every eval gap on the
Rust side except Bevy/ECS, which Foundation has no engine for. The C port, concurrency, library API,
CLI, and refactor gaps are closed by `port-c-config-parser`, `bounded-channel-sum`,
`semver-library-api`, `log-summary-cli`, and `refactor-inventory-module`, each with graders and a
reference solution exercised by `tests/test_evals.py`. `tests/test_scripts.py::BeautifulRustMappingTests` fails when the mapping
stops naming a skill, reference, eval case, or top-level component that exists on disk.

## Toolchain requirement

Compiler-backed checks were validated with the official SDK `foundationc 1.2.3`. The full toolchain
suite (`cmake --preset dev && cmake --build --preset dev && ctest --preset dev`) requires LLVM 21.1
exactly, found through `llvm-config-21`, `LLVM_DIR`, or `LLVMConfig.cmake`. This environment now has
LLVM 21.1.8, so configure and build were verified here as well.

## Known limits

These are environmental blockers, not passes and not optional checks:

- **Full CMake/ctest suite passes.** LLVM 21.1.8, `libsanitizer`, and `gstreamer1-devel` are
  installed; `cmake --preset dev`, `cmake --build --preset dev` (213/213 targets), and
  `ctest --preset dev` pass: 1070/1070 tests, 0 failed, 1 skipped (`tooling.sdk.relocated`), 8392.71
  s total. The first run had three environment failures (`export-vala` needed the sanitizer
  runtime, both `gstreamer-plugin` backends needed GStreamer headers); installing those packages
  fixed them and the clean rerun is fully green.
- **Real client installation does not run.** The `.claude-plugin/` and `.agents/plugins/` manifests
  are validated structurally: names agree, the local source path resolves to this directory, and
  every `skills/*/SKILL.md` is present. Installing from a marketplace needs the client CLI
  (`claude`, `codex`, or another compatible client), which is not installed here. The structural
  test is not an install test. Five newer eval cases were still rerun in isolated `opencode run`
  sessions; see the isolated reruns above.
- **Eval graders are not executed automatically.** Every grader is `type: llm`; there is no local
  runner. The reference solutions and the isolated reruns are adjudicated by hand against the
  grader text, and `tests/test_evals.py` checks the observable facts behind them.
- **Remote MCP is intentionally absent.** There is no portable `plugin.json` or `mcp.json`. The
  skills use the SDK's real local `foundation-mcp` server instead of declaring a remote one; see
  [foundation-mcp.md](foundation-mcp.md).

## Scope

Confirmed with the owner: this repository ships the three skills, their references, evals, the FCS
profile, examples, validators and tests.

The BeautifulRust inventory was reviewed and deliberately not ported: its Node/TypeScript MCP
server (`mcp/`, `mcp.json`), portable `plugin.json`, benchmark harness
(`benchmarks/cross-agent-2026-10/`), banner and icon assets (`assets/`), and GitHub workflows. Those
components serve Rust-specific tooling or release automation, not the Foundation skills. The real
Foundation MCP server is the SDK's local `foundation-mcp`, documented in
[foundation-mcp.md](foundation-mcp.md); the `.claude-plugin/` and `.agents/plugins/` manifests
describe this package without declaring a remote server.
