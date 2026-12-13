# Beautiful Foundation

Three [Agent Skills](https://agentskills.io) that teach coding agents to write, review, and port
idiomatic [Foundation Language 1](https://github.com/mirkobrombin/foundation-lang/blob/main/docs/language.md), plus a drop-in Foundation Code Standard
(FCS) lint profile.

- **`foundation-best-practices`** loads whenever an agent writes or changes Foundation code:
  `.fn` files, packages, ownership, `Result` handling, contracts, services, tasks, channels, C ABI
  code, state machines, pipelines, and tests.
- **`foundation-review`** reviews existing Foundation code, a package, or a diff, and writes a
  prioritized report where every finding cites the rule it breaks and shows the fix.
- **`foundation-port`** ports C, C++, Python, Go, JavaScript, TypeScript, or Rust to Foundation with
  the same behavior, porting the original tests first so the match is provable.
- **`lints/`** is a Foundation Code Standard profile that turns the enforced rules into CI errors.

The guidance is distilled from Foundation's own material, with a condensed digest bundled in the
skill so an agent can consult the original reasoning:

- the [Foundation Language 1 specification](https://github.com/mirkobrombin/foundation-lang/blob/main/docs/language.md),
- the [Foundation Code Standard](https://github.com/mirkobrombin/foundation-lang/blob/main/docs/foundation-code-standard.md),
- the [linter](https://github.com/mirkobrombin/foundation-lang/blob/main/docs/linter.md) and [formatter](https://github.com/mirkobrombin/foundation-lang/blob/main/docs/formatter.md),
- the [compiler architecture](https://github.com/mirkobrombin/foundation-lang/blob/main/docs/architecture.md) and the language's standard library.

Where they disagree, the skill follows the documented language contract.

## Install

Each skill is a folder under `skills/`: `foundation-best-practices/`, `foundation-review/`, and
`foundation-port/`. Install all three; the review and port skills lean on the best-practices skill
for style.

### Any agent

Copy the three folders into the directory your agent reads for skills, for example
`~/.config/agent/skills/` or a project-local `.agent/skills/`:

```sh
cp -r skills/foundation-best-practices skills/foundation-review skills/foundation-port <skills-dir>/
```

Each folder is self-contained: `SKILL.md`, an optional `references/` digest, and evaluation cases.

### Claude Code and compatible plugin clients

The repository ships `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`. Add this
directory as a local marketplace, then install `beautiful-foundation` from it. The plugin serves
the three skills; it does not declare a remote MCP server.

### Codex and `.agents` clients

`.agents/plugins/marketplace.json` points at the same local plugin. Use your client's local
marketplace command with this directory.

### OpenCode

OpenCode discovers skills in `~/.config/opencode/skills/` (global) or `.opencode/skills/`
(project). Symlink or copy all three folders there. Skills load by mention or by the model
deciding they are relevant; they do **not** by themselves create `/<name>` slash commands.
For slash commands, also install the shims in `.opencode/commands/` (included in this repo):

```sh
mkdir -p ~/.config/opencode/skills ~/.config/opencode/commands
for s in foundation-best-practices foundation-review foundation-port; do
  ln -sfn "$PWD/skills/$s" ~/.config/opencode/skills/$s
done
cp .opencode/commands/foundation-*.md ~/.config/opencode/commands/
```

Then `/foundation-best-practices`, `/foundation-review` and `/foundation-port` appear in any
OpenCode session (restart the TUI if it is already running). Per-project use works the same
with `.opencode/skills/` + `.opencode/commands/` at the repo root; the shims in this
repository's `.opencode/commands/` are the source to copy from.

## Use Foundation with a coding agent

The Foundation SDK includes two local tools: `foundationc`, the compiler and linter, and
`foundation-mcp`, a local stdio MCP server that ships the reference, project templates, and the
verification command.

```sh
foundation-mcp config
foundation-mcp init ./order example.order application
cd order
foundation-mcp verify .
foundationc test .
```

The starter declares `language 1` and `fcs strict`. Extend the `Order` state machine, verify, and
run the tests. When you break a state name or remove the documentation above `Order`, verification
reports `FDN1210` or `FCS2001`; see [docs/foundation-mcp.md](docs/foundation-mcp.md) for the full
walkthrough.

## What the skills enforce

The skills and the linter cover the same ground from two sides:

- **Ownership.** Plain reads, `&` edit loans, and `$` transfers are visible at every call site.
  Moves clear the source; `String` and `own T` are move-only; borrows cannot escape.
- **Errors.** Every `Result` is must-use. `else error` is the ordinary unwrap, `Option` uses
  `match`, and one typed error enum per area preserves the payload the caller needs.
- **Concurrency.** `task`, `spawn`, owned handles, structured cancellation, typed channels, and
  `select` with a mandatory `else error` branch.
- **Application declarations.** `state_machine`, `service`, `action`, `pipeline`, and `saga` are
  checked graphs, not metadata decoration.
- **C ABI.** `extern c`, `@layout(c)`, raw pointers, and `unsafe` confined behind a `SAFETY` proof.
- **Style.** FCS `valid`, `standard`, and `strict` profiles, with `foundationc lint` enforcing the
  rules and `foundationc format --check` enforcing layout.

## Lints

Copy the block in [lints/fcs.package](lints/fcs.package) into your `foundation.package` to select
Strict and raise the enforced rules to errors. `foundationc lint .` then fails CI on a finding.
See [lints/README.md](lints/README.md) for the rule table and the suppression syntax.

## Examples

`examples/` holds small complete programs compiled by `scripts/check-examples.py`:
`hello.fn`, `errors.fn`, `ownership.fn`, and `queue-test.fn`.

## Testing the skills

Requires Python 3.9+ and a Foundation SDK on `PATH` (or `FOUNDATIONC` set to the compiler).

```sh
python3 scripts/check-skill.py .
python3 scripts/check-examples.py . --lint
bash scripts/check-lints.sh
python3 -m unittest discover -s tests -v
```

`check-skill.py` validates frontmatter, reference links, eval cases, and plugin manifests.
`check-examples.py` compiles every `foundation` block in the skills and docs, plus `examples/*.fn`,
with `foundationc check`; `--lint` also runs `foundationc lint --profile strict` on each block and
fails on any finding. `check-lints.sh` proves every recommended FCS rule fires on its marked
fixture line and that `lints/fcs.package` promotes those rules to errors. The `tests/` regression
suite exercises each validator against a good tree and a deliberately broken one, checks that the
plugin and marketplace manifests resolve to the skills, and runs a reference solution through each
eval case (`tests/reference/`) to verify the facts its graders depend on. See
[docs/verification.md](docs/verification.md) for the validation matrix and the checks that need a
full LLVM toolchain or a client CLI, and
[docs/beautifulrust-mapping.md](docs/beautifulrust-mapping.md) for the file-by-file audit of the
Rust package this project derives from.

Set `FOUNDATIONC` when `foundationc` is not on `PATH`:

```sh
FOUNDATIONC=/path/to/sdk/bin/foundationc python3 scripts/check-examples.py .
FOUNDATIONC=/path/to/sdk/bin/foundationc bash scripts/check-lints.sh
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Every rule needs a source, every example must compile, and
every FCS rule in the profile must be proven by a fixture.

## License

The repository is dual-licensed under MIT or Apache-2.0; see the root `LICENSE-MIT` and
`LICENSE-APACHE`.
