---
name: foundation-best-practices
description: >-
  Write idiomatic, robust, maintainable Foundation Language 1 code. Use this skill
  whenever you write, review, refactor, debug, or explain Foundation code: packages,
  modules, .fn files, ownership, Result handling, contracts, services, actions, tasks,
  channels, unsafe or C ABI code, state machines, pipelines, sagas, tests, foundation.package,
  or FCS lint findings. Trigger on any mention of Foundation, foundationc, .fn files,
  ownership transfer, edit loans, Result must-use, Foundation Code Standard, FCS rules,
  or the Foundation SDK, even when the user does not ask for "best practices".
  Distilled from the Foundation Language 1 specification, the Foundation Code Standard,
  and the compiler architecture.
---

# Foundation best practices

Distilled from the Foundation Language 1 specification, the Foundation Code Standard, and the
compiler architecture, with a digest of each in `references/`. Where they disagree, this file
takes the documented language contract.

## 1. Mindset

- **Write Foundation-shaped code.** Do not transliterate C, Go, Python, or Rust. Ownership is
  visible at every call site: plain reads, `&` edit loans, `$` transfers. Recoverable failure is
  a must-use `Result`. Absence is `Option`. Polymorphism is a `contract`, not inheritance.
  Application structure is `service`, `action`, `state_machine`, `pipeline`, or `saga` only when
  that declaration adds a checked invariant.
- **Make invalid states unrepresentable.** Prefer an enum to a boolean flag plus a comment, a
  `ctor` that validates once to a struct literal every caller must remember to check, and a
  contract method set to an untyped map of callbacks.
- **Application code is not library code.** Exported package API (UpperCamel declarations)
  follows the API rules below strictly. Internal declarations (lowerCamel or `_` initial) and
  application glue should stay direct: concrete types, plain functions, no speculative
  abstraction.
- **Deterministic cleanup, no hidden lifetime.** The runtime has no garbage collector. Owners
  and Strings drop in reverse declaration order; a custom `drop` runs once. There is no
  exception unwinding: `panic` terminates without running drop glue.
- **Let the tools do the work.** The compiler owns parsing, ownership, and type checking.
  `foundationc format` owns layout, `foundationc imports` owns import order, and
  `foundationc lint` owns the Foundation Code Standard. Spend attention on design.

## 2. Before you hand back code

Run these and fix every finding:

```sh
foundationc imports --check path/to/package
foundationc format --check path/to/package
foundationc lint path/to/package
foundationc check path/to/package          # a library: foundationc package check <dir>
foundationc test path/to/package
```

Use `--write` instead of `--check` to apply imports or formatting. In a repository checkout the
binary is `./build/dev/foundationc`; with an installed SDK it is `foundationc` on `PATH`.

- A new manifest package needs `foundation.lock` first. Run `foundationc package resolve <dir>`
  once before `check`, `lint`, or `test`, and rerun it when dependencies change.

- A lint finding is a defect, not noise. Fix it. A source suppression applies to exactly one
  following line and requires a reason: `// fcs:ignore FCS1001 ABI fixture preserves the external spelling.`
  `FCS9001` (malformed suppression) cannot be suppressed or overridden.
- Select the profile in `foundation.package`: `fcs standard` for applications, `fcs strict` for
  the SDK, public libraries, unsafe boundaries, and framework packages. `--profile` overrides
  one run; `--rule FCS1001=error` overrides one rule.
- Never add a source-level warnings-as-errors switch. CI fails the build, source stays valid.
- `foundationc package check <directory>` is the semantic check for a library, so it does not
  require `main`. Use it for packages without an entry point.

## 3. Ownership and places

Foundation has two bindings: `const` for immutable and `var` for reassigned or editable. `let`
is retired and rejected. Use `const` unless the binding is reassigned or is the root of an `&`
borrow.

**Call-site markers are the ownership model.**

- A plain argument is a read-only borrow for the call. A non-copy value cannot be retained or
  mutated.
- `&place` grants one exclusive edit loan. The parameter is `&name Type`, and the call is
  `call(&place)`. No other read or edit may coexist with it.
- `$place` transfers ownership. The parameter is `$name Type`, and the call is `call($place)`.
  The place is unavailable afterward. A temporary is already fresh and a copy value does not
  change ownership, so neither needs `$`.
- The same markers appear on receivers (`self`, `&self`, `$self`) and closure captures
  (`capture(value, &editable, $owned)`).

**Move, do not copy by accident.** Assignment and argument passing never clone. A value is copy
only when every field is a copy type. `String`, `own T`, a struct or enum containing either, and
any struct with a custom `drop` are move-only.

**Use `replace` when you need the old value.** It evaluates the replacement first, evaluates the
place once, moves the old value out, stores the new one, and returns the old value. The place must
be a mutable local, field, or element; a borrow parameter is not a valid target.

```foundation
// A movable value that a swap replaces.
struct Slot {
    value i32
}

fn swap() Slot {
    var slot = Slot { value = 1 }
    const old = replace slot with Slot { value = 2 }
    old
}
```

Indexed mutation follows the same rule: writing `values[index]` requires a `var` root or an `&`
slice parameter, and the index is `usize`.

**Destructure when every field is needed.** A complete struct pattern consumes the value and
moves its fields. `as` renames a binding. A custom-drop struct cannot be destructured.

```foundation
// A message split into its payload and count.
struct Packet {
    payload String
    count i32
}

fn split($packet Packet) String {
    const Packet { payload count as itemCount } = packet
    discard itemCount
    payload
}
```

**Borrows are transient.** A read or edit loan cannot be stored in a field, payload, or local,
and cannot be returned. A graph that needs non-owning edges stores stable IDs or handles and
resolves them through an owned manager. Recursive values use an owner edge: `Option<own Node>` is
finite; an inline cycle is rejected.

**Prefer unique ownership.** `own T` is the only heap owner, and `own expression` allocates. Add
`std.concurrent` transferability or a manager only when the design truly shares. Use
`std.safemap` or `std.collections` rather than inventing a reference-counted graph.

**Freeze after setup.** Build a value in a `var`, then bind it with `const` so later code cannot
mutate it by accident.

## 4. Types and API design

### Naming

| Item | Case | Notes |
|---|---|---|
| Packages, locals, parameters, fields | `lowerCamelCase` | Fields follow the same rule |
| Types, exported declarations | `UpperCamelCase` | Export is an ASCII uppercase initial |
| Internal declarations | `lowerCamelCase` or `_` initial | Package-private by case |
| Primitive machine types | lowercase | `bool`, `i32`, `u64`, `f64`, `usize`, `void`, `never` |
| Nominal types | `UpperCamelCase` | `String`, `UUID`, `Option<T>`, `Result<T, E>` |

- Follow the standard-library naming shape: `Len(self) i32`, `Name(self) String`,
  `IsEmpty(self) bool`. If you implement `Len`, implement `IsEmpty`. This is convention, not an
  FCS rule.
- Foundation has no `as` casts. Numeric conversion is `Target.From(value)`, and string parsing is
  the named operation in `std.parse`, such as `parse.I32(value)`.
- Constructors use `ctor New(...)` for the canonical path and a precise UpperCamel name for an
  alternative. A fallible constructor writes `Result<E>` (the owner is implicit). Use
  `Type.Name(...)` at the call site.
- Error types read verb-object-error: `ParseError`, `RegisterError`, not `ErrorParse`.
- Attribute names are UpperCamel when exported, lowercase when package-private.

### Model the domain with types

- **A boolean parameter is a design smell**, not an FCS violation. `report(true)` is unreadable
  and cannot grow a third mode. Prefer an enum (`Verbosity.Summary`, `Verbosity.Full`) or two
  methods. A private helper a few lines from its call sites may still take a `bool`.
- **Named fields over tuples.** Foundation has no tuple type; use a named struct when a result
  carries more than one value.
- **`Option` for absence, never a sentinel** such as `-1`, `""`, or a zero handle.
- **Data-carrying enums** instead of "field X is meaningful only when Y is set".
- **Independent flags** become an options struct with named fields and a `ctor`, or distinct
  enum variants. Do not pass a raw bitmask.
- **Use the standard type:** `std.time` for durations and instants, `std.path` for paths,
  `UUID` for identifiers, `std.bytes.Bytes` for binary data, `std.collections.List<T>` for an
  ordered owner, `std.collections.Queue<T>` for FIFO. Do not rebuild them.
- **Explicit widths.** `int` and `float` do not exist. Choose `i32`, `i64`, `f64`, or `usize`
  deliberately.
- **Numeric conversion is checked.** `Target.From(value)` returns the target when every source
  value fits, and `Result<Target, NumberError>` when it can overflow, underflow, be non-finite,
  or lose precision. Handle `OutOfRange`, `NonFinite`, and `PrecisionLoss` at the boundary.

### Visibility and evolution

- Private by default. An ASCII uppercase initial exports from the package or type; lowercase or
  `_` keeps it internal. Widening visibility later is non-breaking; narrowing it is breaking.
- Export only what a consumer needs. A public field is a promise; keep invariant-bearing fields
  internal and expose a method.
- Exported enums are closed. Adding a variant is a source-compatible change only for an
  exhaustive consumer that you also update; treat it as a compatibility decision and document it.
- Contracts compose behavior. Seal a contract you do not want implemented outside the package by
  keeping its required methods package-private or by documenting it as internal.
- Do not expose a native handle, raw pointer, or ABI struct through an ordinary package API when
  a Foundation value can wrap it.

### Constructors and defaults

- Prefer `ctor` when construction validates or coordinates fields. A `ctor` has no receiver and
  validates its owner before returning. Multiple constructors may coexist.
- A field default runs for every construction that omits it and is checked as a zero-argument
  function. Use a default only when it is valid for every path; require the field otherwise.
- Group four or more loose arguments into a semantic struct. `Deposit.New(account, amount)`, not
  four unrelated `String` and `u64` parameters.
- A constructor that can fail returns `Result<E>`; callers must handle it. Never signal failure
  with a partially initialized value.

### Contracts and generics

- Define a contract only for generic programming or a public extension point. Put ordinary
  behavior in methods; a contract used once is indirection.
- Keep required methods minimal and provide defaults for everything derivable from them. A
  `$self` requirement cannot have a default.
- Use `delegate field as Contract` to forward a missing method set. A local method wins. Do not
  reimplement forwarding by hand.
- Prefer concrete types, then a generic constrained by `Contract`, then a borrowed contract
  (`Counter`), and finally `own Contract` only when heterogeneous owned storage is required.
  Static dispatch is the default; do not introduce an existential for convenience.
- Add `transferable` only at an executor boundary: `transferable fn(P) R`, `T transferable`.
  Do not add it to ordinary collection or transformation helpers.
- Foundation has no polymorphic recursion and no method-local type parameters. Factor a
  recursive algorithm into a free generic function when needed.

## 5. Errors, Result, and panic

Pick the mechanism by contract:

| Situation | Use |
|---|---|
| Absence is normal (`Option`, empty lookup) | `Option<T>` |
| The caller must know what went wrong | `Result<T, E>` |
| A broken invariant or process-fatal condition | `panic(message)` |

**Every `Result` is must-use.** It must be returned, matched, passed to a consumer, unwrapped
with `const ... else`, or explicitly consumed with `discard`. A dropped temporary, an unhandled
binding, and an assignment that replaces an unhandled result are compile errors.

**Unwrap a `Result` with `else`, not `unwrap`.** The language has no `unwrap`. `Option` is not a
`Result` and has no `else`; use `match` for it.

```foundation
// Why a configured port is rejected.
enum ConfigError {
    // No port was configured.
    MissingPort

    // The configured value is outside 1 through 65535.
    PortOutOfRange(value i32)
}

fn checkedPort(configured Result<i32, ConfigError>) Result<i32, ConfigError> {
    const port = configured else error {
        return .Err(error)
    }
    if port < 1 || port > 65535 {
        return .Err(.PortOutOfRange(port))
    }
    .Ok(port)
}

fn portFromOption(configured Option<i32>) Result<i32, ConfigError> {
    const port = match configured {
        Some(value): value
        None: { return .Err(.MissingPort) }
    }
    if port < 1 || port > 65535 {
        return .Err(.PortOutOfRange(port))
    }
    .Ok(port)
}
```

`const value = result else error { ... }` binds the `Err` payload. `else { ... }` ignores the
payload but still destroys it. The failure block must exit with `return` or `panic`.

**Match instead of check-then-read.** Use `match` for a closed decision; bind the payload and
handle it. Do not test an Option or Result and then unwrap it separately.

**`discard` is an explicit decision.** Use it for an intentionally ignored value, including an
owned value whose cleanup matters. Standard source makes the reason visible in the callee name or
an adjacent comment; Strict requires a reason for every discarded `Result`.

**No exceptions.** There is no `try`, `throw`, `catch`, or implicit propagation. A panic is
fatal, runs no drop glue, and is reserved for broken invariants. Do not use it for user input or
a recoverable I/O failure.

**Every intentional panic explains the invariant with its values:**
`panic("queue invariant failed: count exceeds capacity")`. Prefer a checked `Result` whenever the
caller can act.

**Error values preserve the payload.** An error enum carries the field, path, or code the caller
needs. Do not collapse failures to a message string. Use `std.errors.Many<E>` when several
typed errors accumulate, and `std.errors.Coded<E>` when transport needs a stable code.

**Destructors never fail, panic, or block.** A custom `fn drop(&self) void` releases resources
best-effort. Provide an explicit `fn Close($self) Result<void, E>` when teardown can fail.

## 6. Everyday idioms

- **`match` is exhaustive.** Cover every variant. A literal arm precedes the binding arm for the
  same variant. A guarded arm does not establish exhaustiveness. An unguarded wildcard `_:` is
  last. Bind an enum payload and use a nested `match` when the payload is itself an enum.
- **Simple postfix conditionals** are idiomatic only when the condition and both values are
  simple: `const code = 0 if ready else 1`. Every other `if`, `else`, `loop`, and branch uses
  braces. A braceless guard is exactly one line: `if !name return .Err(.EmptyName)`.
- **`if` accepts only `bool`.** The unary `!value` is an empty test for `String` and collections
  that provide `IsEmpty`; it does not apply to `Option`, `Result`, numbers, or `UUID`.
- **Loops.** Use `for value in sequence`, `for index, value in sequence`, and
  `for &value in sequence` for an editable sequence. Use `while` for an open-ended condition. An
  iterator provides `fn Next(&self) Option<T>`.
- **String has no integer indexing.** Use `std.text` operations and byte length. `left + right`
  allocates; `String += String` concatenates. Compare with `==`/`!=`.
- **Build long strings with `std.text.Builder`**, not repeated `+`. Finish it explicitly and
  handle the closed-builder error.
- **Use `std.format`** for primitive-to-String conversion, and `std.text.Builder` to assemble
  longer output.
- **Name magic numbers.** `const maxAttempts = 1024` with a comment saying where the bound comes
  from and what changing it affects.
- **Imports are file-local and qualified.** One package per import; no glob import syntax.
  `import example.math as numbers` binds `numbers`. Write types and values qualified by the
  package alias.
- **Do not hide work in an `if` expression.** A block expression is fine when the branch needs
  statements; otherwise use a named `const`.

## 7. Concurrency and tasks

- A `task` is a typed suspendable function. `spawn call` returns an owned `Task<T>`; there is no
  `async`/`await` and no implicit detached work.
- **Keep the handle.** `$handle.wait()` consumes it and moves the result once. Dropping a live
  handle requests cancellation and joins. For work that outlives its lexical scope, transfer
  the handle to an explicit supervisor (`foundation.worker.Supervisor`) or stop using a detached
  shape.
- **Cancellation is explicit.** Keep a `std.concurrent.CancellationSource` at the owner and move
  a fresh `Cancellation` token into each task. Cancellation is not a timeout, a channel close, or
  a panic.
- **Channels are directional.** `Sender<T>` and `Receiver<T>`; `send` and `receive` suspend the
  task and return `Result`. Only `Sender<T>` clones, preserving one FIFO transport.
- **`select` chooses the first ready branch in source order.** A timeout is a ready branch only
  when no operation completed in time. Handle `Closed` and `Cancelled` through the mandatory
  `else error` branch.
- **Never block the executor.** A potentially blocking C call is a `@blocking` import and is
  valid only as a standalone binding or `discard` inside a task. CPU-bound work yields or moves
  to a worker pool.
- **Respect transferability.** A value crosses an executor boundary only when its type is
  structurally transferable. `transferable fn` proves the closure environment; a custom-drop
  struct needs `@concurrent.Transferable()` and every field is still checked.
- **Tasks belong to a hosted target.** A freestanding package rejects tasks, channels, `select`,
  `@blocking`, and `@callback`.

## 8. Unsafe and the C ABI

- Use `unsafe` only for raw pointer construction, arithmetic, dereference, slice storage access,
  and native calls whose signature contains a raw pointer. Reach for a checked Foundation value
  first.
- **Every unsafe block has an immediately preceding `SAFETY` proof.** The compiler requires it.
  State why the pointer is live, aligned, in bounds, and exclusively borrowed. Keep the block as
  small as possible and return a safe value from it.
- **No unsound safe function.** A safe function that can cause undefined behavior through safe
  calls is unsound. Confine raw work to a module that upholds the invariant.
- **No managed pointers at the boundary.** Strings are borrowed; owners and managed values cannot
  cross. Use an opaque handle plus explicit destroy, or an `@layout(c)` struct of ABI-safe
  values.
- **Declare native shapes, not preprocessor branches.** `@layout(c)`, `@packed`, `@align(N)`,
  `@bits(W)`, `@flexible`, and `union` describe C memory. Native headers, libraries, and link
  options belong in `foundation.package`. `@target` selects Foundation declarations; there is no
  `#if`.
- **FFI allocates and frees on the same side.** Wrap a C-owned pointer in an owned Foundation
  type whose `drop` releases it. Check for null and return `Result`.
- **`@blocking` and `@callback` are task-bound.** They cannot be called from ordinary functions
  or used as function values. A callback completes exactly once, including after cancellation.
- **Panic does not unwind across C.** Translate a native failure into a typed `Result` at the
  adapter boundary. Do not let a foreign exception or panic cross Foundation frames.

## 9. Packages, modules, dependencies

- A package is a directory with `foundation.package` and a matching `foundation.lock`. Use
  `language 1`; do not mix the legacy `sdk` directive with it.
- Keep one responsibility per package. Put universal facilities in `std.*` and application
  architecture in `foundation.*`; a user package imports both, never the reverse.
- Name a module file after its primary item. Files with the same package name share
  package-internal declarations; crossing a package requires an import and an exported
  (uppercase) declaration.
- **The lock is executable truth.** Do not hand-edit `foundation.lock`. Resolve or update through
  `foundationc package resolve` and `foundationc package update`. Pin an SDK dependency with
  `dependency <name> <requirement> sdk <sdk-relative-path>`.
- Declare test-only dependencies with `scope test` and keep their tree under `test_source`; do
  not import test code from production.
- Declare supported targets with `target <selector>` and select code with `@target(...)`. Do not
  hide platform policy in a runtime branch when a compile-time target exists.
- **Never commit generated artifacts:** `zz*` workspace files, derived application hosts, build
  output, or compiler-derived declarations. Derive them in the compiler model and inspect with
  `emit-app-plan` or `emit-app-host`.
- Every dependency costs resolution, supply-chain exposure, and compatibility surface. Prefer the
  standard library and the existing runtime.

## 10. Documentation and comments

- A contiguous `//` block immediately above a declaration, field, variant, or parameter is
  Markdown documentation for that symbol. `/* ... */` is an implementation note and does not
  attach.
- Document what the signature cannot say: contracts, ownership transfer, failure conditions,
  units, and non-obvious policy. Do not restate the name or type.
- Write the first sentence as a complete one-line summary. Use backticks when naming a parameter,
  type, function, field, or literal; documentation is prose, not a semantic language.
- There are no `@param`, `@return`, or `@throws` tags. The compiler already knows those facts.
- `NOTE`, `TODO`, `FIXME`, and `SAFETY` are recognized markers. Their lint rules are off by
  default and configurable per project. `SAFETY` is mandatory before every unsafe block
  regardless of lint configuration.
- Strict documentation is required for every exported type, contract, attribute, function,
  method, field, and enum variant. Standard makes it optional.
- Comments explain why. No design journals, rule-compliance tables, or commented-out code.

## 11. Tests

- Declare tests with a unique, behavior-named string: `test "rejects an empty port" { ... }`.
  `foundationc test` compiles each body as an independent process, continues after a failure,
  checks for live allocations, and returns failure when any test fails.
- Use `expect(condition)` for a checked condition, `fail(value)` for an unexpected path, and
  `pass()` only when reaching the path is the assertion.
- Test observable behavior and properties (round-trips, ordering, idempotence), not restated
  constants or mirrored branches.
- Keep setup inside the test body or an ordinary helper. Use `@target` for platform-specific
  tests instead of a runtime platform branch.
- Anything doing I/O, time, randomness, or network must be injectable: take a package-level
  function value or an explicit dependency, not a hidden global.
- Write a failing test before fixing a bug. Cover each feature combination and each
  platform-specific path.
- Assertions get context so failures read well. Prefer comparing values and naming the input.

```foundation
import std.collections

test "queue preserves FIFO order" {
    const queue = collections.NewQueue<i32>()
    var owned = queue
    owned.Enqueue(1)
    owned.Enqueue(2)
    const first = match owned.Dequeue() {
        Some(value): value
        None: fail("queue should not be empty")
    }
    expect(first == 1)
}
```

## 12. Performance, in order

Design for correctness and readability first; optimize after measuring.

- Prefer ownership moves and `replace` over copying. A move is the normal path; a copy is a
  deliberate choice.
- Prefer `[T]` for a read-only sequence parameter and `&values [T]` when the callee must edit elements.
  Passing a fixed array erases its length without allocation.
- Build long strings with `std.text.Builder`; pass an output builder to a hot function instead of
  returning many intermediate Strings.
- Use `std.collections.List<T>` for an unbounded owner and a fixed array for a known small size.
  Do not allocate a container for a value that fits inline.
- Batch channel or task work instead of one suspension per item.
- A faster algorithm beats micro-optimization. Measure with the C and LLVM backends before
  claiming a win.

## 13. Final checklist

Before returning Foundation code, confirm:

- `foundationc imports --check`, `format --check`, `lint`, `check`, and `test` are clean.
- No `let`; `const` unless reassigned or the root of an `&` borrow.
- Every call-site ownership marker matches its parameter: plain, `&`, or `$`.
- Every `Result` is returned, matched, passed, unwrapped with `else`, or explicitly discarded
  with a reason; no `unwrap`.
- No panics for expected failures; every panic names the invariant and relevant values.
- Shared signatures avoid boolean mode flags, sentinel absence values, and raw bitmasks; this is
  design advice, not an FCS finding.
- Exported names are UpperCamel and documented; internal names are lowerCamel or `_`.
- Constructors validate once; fields carry defaults only when valid for every path.
- Every unsafe block is narrow and preceded by a `SAFETY` proof; managed values do not cross the
  C ABI.
- `match` is exhaustive, literal arms precede binding arms, and a wildcard is last.
- No generated artifacts, no hand-edited lock, no imports into unqualified scope.
- Tests cover the behavior, not the implementation.

## References

Read these when you need the reasoning behind a rule or a complete checklist for a task:

- `references/language.md`: the Language 1 surface: syntax, ownership, contracts, enums,
  tasks, workflows, C ABI, and freestanding rules.
- `references/code-standard.md`: every FCS profile and rule, layout, naming, and suppression.
- `references/ownership.md`: moves, edit loans, `replace`, destructuring, drop, and recursion.
- `references/errors.md`: `Result` must-use, `else`, typed error design, and panic policy.
- `references/concurrency.md`: tasks, cancellation, channels, `select`, and transferability.
- `references/application.md`: services, constructors, actions, DI, routes, state machines,
  pipelines, and sagas.
- `references/c-abi.md`: `extern c`, `@layout(c)`, raw pointers, unsafe, and freestanding hooks.
