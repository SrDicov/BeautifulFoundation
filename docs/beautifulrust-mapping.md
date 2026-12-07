# BeautifulRust to BeautifulFoundation mapping

This is the audit trail for building BeautifulFoundation from BeautifulRust. It records where
every part of the Rust package went, what replaced it, and what was dropped on purpose. The
Foundation skills are not a transliteration: each reference is synthesized from Foundation
Language 1, the Foundation Code Standard, and the compiler, using the Rust package only as a
structural model.

- Source: `BeautifulRust` `1.6.0` (196 files).
- Target: `BeautifulFoundation` `0.1.0` (146 files).
- Rule applied everywhere: keep the shape that solves the same problem for Foundation; delete
  Rust-only machinery instead of imitating it.

## Top-level inventory

| BeautifulRust | Files | Disposition in BeautifulFoundation |
| --- | ---: | --- |
| `skills/` | 131 | Ported as three skills, seven references, eight eval cases. |
| `mcp/` | 22 | Dropped. The Foundation SDK ships a real local `foundation-mcp`; a second server would duplicate it. |
| `benchmarks/` | 7 | Dropped. Cross-agent benchmark harness is release tooling, not a skill. |
| `.github/` | 5 | Dropped. Out of the confirmed scope; the parent repository already owns CI. |
| `scripts/` | 6 | Four ported or adapted, two dropped (`build-mcp-data.py`, `package-openai-plugin.py`). |
| `lints/` | 4 | Replaced by `lints/fcs.package`, a lint fixture, and `lints/README.md`. |
| `.claude-plugin/` | 3 | Two manifests kept, icon dropped. |
| `.agents/` | 1 | Kept. |
| `assets/` | 3 | Dropped. No portable plugin icon or banner in scope. |
| `docs/` | 1 | Replaced by the real SDK server guide; no MCP plan is shipped. |
| `examples/` | 1 | Replaced by four runnable `.fn` examples plus the review reference. |
| `tests/` | 3 | Rewritten for Foundation; extended with eval and manifest checks. |
| root files | 9 | Six kept or rewritten, three dropped. |

Root files:

| BeautifulRust | Disposition |
| --- | --- |
| `README.md` | Rewritten for Foundation: install, SDK flow, skills, lints, examples, tests. |
| `CONTRIBUTING.md` | Rewritten: Foundation change rules, FCS gate, AI disclosure. |
| `CHANGELOG.md` | Rewritten with the initial Foundation release. |
| `plugin.json` | Dropped as a portable manifest. A remote/portable MCP declaration would be fiction. |
| `mcp.json` | Dropped with the MCP server. |
| `PRIVACY.md` | Dropped. BeautifulFoundation ships no server and collects nothing. |
| `LICENSE` | Not copied. The parent repository already provides `LICENSE-MIT` and `LICENSE-APACHE`; the plugin declares `MIT OR Apache-2.0`. |
| `.gitattributes` | Dropped. It only marked `assets/` and `benchmarks/` as vendored. |
| `.gitignore` | Adapted for Foundation build and SDK artifacts. |

## Skills

The three skills keep the same jobs and the same section order, with Foundation semantics.

| BeautifulRust | BeautifulFoundation | Change |
| --- | --- | --- |
| `rust-best-practices` (13 sections) | `foundation-best-practices` (13 sections) | Same outline: mindset, hand-back, ownership, types/API, errors, idioms, concurrency, unsafe/FFI, packages, docs, tests, performance, checklist. Every rule restated for Foundation. |
| `rust-port` (6 sections) | `foundation-port` (6 sections) | Same flow: understand, port tests first, design the Foundation API, stay proportionate, verify, write `PORTING.md`. |
| `rust-review` (5 sections) | `foundation-review` (5 sections) | Same flow: scope, tools first, priority order, report shape, offer lints. Adds mandatory high-signal checks and FCS codes. |

Section mapping for the writing skill:

| Rust topic | Foundation counterpart |
| --- | --- |
| Ownership and borrowing | `ownership.md`: plain reads, `&` edit loans, `$` transfers, places, cleanup. |
| Types and API design | `language.md` and `code-standard.md`: structs, enums, contracts, `Result<E>` constructors, visibility. |
| Errors and panics | `errors.md`: `Option` vs `Result`, `else error`, `else {}`, `discard` with a reason, `panic` only for broken invariants. |
| Everyday idioms | `language.md`: `match`, postfix conditionals, slices, `std.text`, `std.format`. |
| Concurrency and async | `concurrency.md`: `task`, `spawn`, `Task<T>`, channels, `select`, structured cancellation. Foundation has no `async`/`await`. |
| Unsafe and FFI | `c-abi.md`: `extern c`, `@layout(c)`, raw pointers, `unsafe`, `SAFETY`, freestanding. |
| Crates, modules, dependencies | `language.md` and `code-standard.md`: `foundation.package`, `imports`, lock file, `dependency ... sdk`, package layout. |
| Documentation and comments | `code-standard.md`: `//` attached docs, FCS2001, no `///` punctuation. |
| Tests | `language.md`: `test "name"` blocks, `foundationc test`, test source. |
| Performance | `ownership.md` and `language.md`: arenas, slices, no hidden allocation, `std` over new dependencies. |
| Bevy | No equivalent. `application.md` covers the closest Foundation structure (`service`, `action`, `state_machine`, `pipeline`, `saga`). |

## References

BeautifulRust ships six digests of external Rust guides. BeautifulFoundation ships seven
references written from the Foundation specification and compiler; the Rust files only suggested
the topics.

| BeautifulRust reference | Lines | Foundation counterpart | Why |
| --- | ---: | --- | --- |
| `google-rust-style-guide.md` | 208 | `code-standard.md` | FCS profiles, rule table, layout, docs, suppression. |
| `rust-api-guidelines.md` | 214 | `language.md`, `code-standard.md`, `application.md` | Types, visibility, constructors, declarations, checked graphs. |
| `effective-rust.md` | 196 | `ownership.md`, `errors.md` | Moves, borrows, `Result`, error payloads. |
| `rust-design-patterns.md` | 184 | `application.md`, `concurrency.md` | State machines, services, pipelines, tasks, channels. |
| `microsoft-rust-guidelines.md` | 269 | `c-abi.md`, `concurrency.md`, `ownership.md` | FFI safety, raw pointers, cancellation, ownership. |
| `bevy.md` | 142 | Dropped | Foundation has no game engine or ECS. The file would be invented content. |
| — | — | `language.md` (new) | Foundation-only language digest. |
| — | — | `code-standard.md` (new) | Foundation-only FCS digest. |

## Evals

BeautifulRust has eight cases and 85 graders. BeautifulFoundation has eight cases and 54 graders.
The reduction is deliberate: several Rust cases test surfaces Foundation does not have (Bevy/ECS),
and eight representative cases cover the three skills and all five former gaps end to end.

| BeautifulRust case | Graders | Foundation disposition |
| --- | ---: | --- |
| `rust-best-practices/evals/bevy-arena-regen` | 10 | Dropped: Bevy/ECS has no Foundation equivalent. |
| `rust-best-practices/evals/log-summary-cli` | 8 | Replaced by `log-summary-cli` (7 graders), a Foundation CLI that reads a bounded log file, handles path errors, sorts level counts, and reports skipped lines. |
| `rust-best-practices/evals/refactor-inventory-module` | 12 | Replaced by `refactor-inventory-module` (6 graders), which extracts the duplicated validation, negative check, and clamp while keeping the tests and behavior unchanged. |
| `rust-best-practices/evals/semver-library-api` | 10 | Replaced by `semver-library-api` (8 graders), which designs a typed `Version` parse/compare API with a typed error and tests. |
| `rust-port/evals/port-c-config-parser` | 11 | Replaced by `port-c-config-parser` (7 graders), which ports the same C parser and its assertions to a typed Foundation `Result`. |
| `rust-port/evals/port-python-task-graph` | 11 | Replaced by `port-python-slugify` (8 graders) as the Python port case. |
| `rust-review/evals/review-bevy-arena` | 11 | Dropped with Bevy. |
| `rust-review/evals/review-inventory-module` | 12 | Replaced by `review-ports` (7 graders), which plants FCS findings instead of Rust findings. |

Foundation eval assets:

| Foundation case | Graders | Input | Reference solution |
| --- | ---: | --- | --- |
| `parse-port-range` | 5 | None (prompt creates the package). | `tests/reference/parse-port-range/` |
| `bounded-channel-sum` | 6 | None (prompt creates the package). | `tests/reference/bounded-channel-sum/` |
| `semver-library-api` | 8 | None (prompt creates the package). | `tests/reference/semver-library-api/` |
| `log-summary-cli` | 7 | None (prompt creates the package). | `tests/reference/log-summary-cli/` |
| `refactor-inventory-module` | 6 | `foundation.package`, `src/inventory.fn`, `tests/inventory_test.fn`. | `tests/reference/refactor-inventory-module/` |
| `port-python-slugify` | 8 | `slugify.py`, `test_slugify.py`. | `tests/reference/port-python-slugify/` |
| `port-c-config-parser` | 7 | `config.h`, `config.c`, `test_config.c`. | `tests/reference/port-c-config-parser/` |
| `review-ports` | 7 | `foundation.package`, `foundation.lock`, `src/main.fn`. | `tests/reference/review-ports/REVIEW.md` |

### Coverage gaps, stated plainly

No Rust eval surface is now left unrepresented. The five former gaps are closed:

- C port: `port-c-config-parser` ports the config parser and its assertions with tests first and no
  FFI.
- Concurrency: `bounded-channel-sum` grades `task`, `spawn`, a bounded channel, and cancellation.
- Library API: `semver-library-api` designs a typed `Version` parse/compare API with a typed error.
- CLI: `log-summary-cli` builds a bounded file-reading CLI with path errors and sorted output.
- Refactor: `refactor-inventory-module` extracts shared helpers and proves the unchanged tests
  still pass.

The only Rust eval surface without a Foundation counterpart is Bevy/ECS (`bevy-arena-regen`,
`review-bevy-arena`), dropped on purpose because Foundation has no game engine or ECS. The suite has
eight cases and 54 graders against Rust's eight cases and 85 graders because several Rust graders
check Rust-specific mechanics (Cargo version ranges, `PathBuf`, serde) with no Foundation
equivalent; the Foundation cases grade the same behavior with Foundation tools. This is behavioral
coverage, not byte-for-byte parity.

## Tooling

| BeautifulRust | BeautifulFoundation | Change |
| --- | --- | --- |
| `scripts/check-skill.py` | `scripts/check-skill.py` | Rewritten for Foundation skills, references, eval shape, manifests. |
| `scripts/check-examples.py` | `scripts/check-examples.py` | Rewritten for `foundationc check`; added `--lint` for Strict lint on every compiled block. |
| `scripts/check-lints.sh` | `scripts/check-lints.sh` | Rewritten to prove FCS rules, not clippy lints. |
| `scripts/examples.json` | `scripts/examples.json` | Kept: per-block preludes and first-line guards. |
| `scripts/build-mcp-data.py` | Dropped | The SDK server owns its own index; nothing to build. |
| `scripts/package-openai-plugin.py` | Dropped | No portable OpenAI plugin package in scope. |
| `lints/lints.toml`, `lints/clippy.toml` | `lints/fcs.package` | Cargo/clippy config replaced by an FCS manifest block. |
| `lints/check/` (Cargo crate) | `lints/check/` (Foundation package) | One marked violation per rule, checked by `check-lints.sh`. |
| `tests/test_check_examples.py` | `tests/test_scripts.py` | Adapted and extended with the Strict-lint and prelude-line cases. |
| `tests/test_check_skill.py` | `tests/test_scripts.py` | Adapted to Foundation manifests and eval shape. |
| `tests/test_package_openai_plugin.py` | Dropped | The packaging script is dropped. |
| — | `tests/test_evals.py` (new) | Runs each reference solution and asserts the facts the graders depend on. |

## Documentation

| BeautifulRust | BeautifulFoundation |
| --- | --- |
| `README.md` | `README.md`: install, real `foundation-mcp` flow, skills, lints, examples, tests, license. |
| `CONTRIBUTING.md` | `CONTRIBUTING.md`: one rule per source, FCS gate, AI disclosure, Foundation change rules. |
| `CHANGELOG.md` | `CHANGELOG.md`: initial release entry. |
| `docs/mcp-server-plan.md` | `docs/foundation-mcp.md`: the shipped SDK server, not a plan for a new one. |
| `examples/review-inventory.md` | `tests/reference/review-ports/REVIEW.md`: a Foundation review report used by the eval. |
| `PRIVACY.md` | None: no server, no data collection. |

## What was intentionally not ported

- The TypeScript MCP server (`mcp/`, `mcp.json`, `mcp/api/index.mjs`) and its tests. The SDK's
  local `foundation-mcp` is the real server and is documented instead.
- Portable `plugin.json` and plugin icons. They describe remote capabilities the package does not
  have.
- Benchmarks, workflows, issue templates, banner assets, and the OpenAI packaging script. They are
  release or presentation tooling, not Foundation skills.
- The six Rust reference digests as files. Their topics are re-derived from Foundation sources;
  copying Rust advice would violate the "100% Foundation" requirement.

## Verification

`docs/verification.md` records the commands, the last results, and the manual limits. In short:

```sh
python3 scripts/check-skill.py .
python3 scripts/check-examples.py . --lint
bash scripts/check-lints.sh
python3 -m unittest discover -s tests -v
```

`tests/test_scripts.py::BeautifulRustMappingTests` fails when this file stops naming a Rust eval
case, skill, or reference that exists on disk, so the audit cannot drift silently.
