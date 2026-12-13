# Errors, `Result`, and panic

Pick one mechanism per situation and let the type say which one.

| Situation | Use |
|---|---|
| Absence is normal: empty lookup, optional input | `Option<T>` |
| The caller must know what failed | `Result<T, E>` |
| A broken invariant or process-fatal condition | `panic(message)` |

## `Option` is not `Result`

`Option<T>` has `Some(T)` and `None`. It is not must-use, has no `else` form, and does not carry
an error. Use `match` to read it:

```foundation
// Why a configured port is rejected.
enum ConfigError {
    // No port was configured.
    MissingPort

    // The configured value is outside 1 through 65535.
    PortOutOfRange(value i32)
}

fn portFromOption(configured Option<i32>) Result<i32, ConfigError> {
    const port = match configured {
        Some(value): value
        None: { return .Err(.MissingPort) }
    }
    .Ok(port)
}
```

Do not model absence with `-1`, `""`, a zero handle, or a boolean companion field.

## Every `Result` is must-use

A `Result` must be returned, matched, passed to a consumer, unwrapped with `const ... else`, or
consumed with `discard`. A dropped temporary, an unhandled binding, and an assignment that
replaces an unhandled result are compile errors. This is checked across branches, loops, and
exhaustive match arms.

`const value = result else error { ... }` binds the `Err` payload. `const value = result else { ... }`
ignores the payload but still destroys it. The failure block must exit with `return` or `panic`.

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
```

- `else error` is the ordinary unwrap. Do not invent an `unwrap`/`expect` pair.
- `else {}` is the explicit "payload does not matter" form. It is not an ignore of the failure.
- `discard result` is a deliberate decision to drop the failure. Standard source makes the reason
  visible in the callee name or an adjacent comment; Strict requires a reason comment for a
  discarded `Result` (`FCS4001`).
- `var` cannot use an `else` block.

## Design error values for the caller

- Use one error enum per area, with a variant per condition the caller can act on.
- Preserve the payload the caller needs: field name, offending value, path, byte offset, or stable
  code. Do not flatten every failure into `String`.
- Name errors verb-object-error: `ParseError`, `RegisterError`, `ConfigError`.
- A fallible constructor writes `Result<E>`; the owner type is implicit. A constructor never
  returns a partially initialized value.
- Use `std.errors.Many<E>` to accumulate several typed errors in append order, `Finish()` to turn
  an empty aggregate into `Ok` and a non-empty one into `Err`, and `std.errors.Coded<E>` when a
  transport needs a stable code.
- Panic is not an error variant. Do not catch it, do not use it for user input, and do not use it
  for a recoverable I/O failure.

## Match instead of check-then-read

`match` is exhaustive and evaluates its scrutinee once. Bind the payload and handle it:

```foundation
// Why a configured port is rejected.
enum ConfigError {
    // No port was configured.
    MissingPort

    // The configured value is outside 1 through 65535.
    PortOutOfRange(value i32)
}

fn describe(value Result<i32, ConfigError>) String {
    match value {
        Ok(number): "number"
        Err(error): match error {
            MissingPort: "missing"
            PortOutOfRange(port): "range"
        }
    }
}
```

- A literal arm precedes the binding arm for the same variant.
- A guarded arm does not establish exhaustiveness.
- An unguarded wildcard `_:` is last. Use it only when the omitted variants genuinely share one
  policy.
- A payload binding is read-only while its guard runs; the guard cannot consume it or move another
  outer binding.
- When a payload is itself an enum, bind it and use a nested `match` instead of naming a variant as
  the binding.

## Panic

`panic(message)` returns `never`, is fatal, and does not unwind. It runs no drop glue, so a panic
must not be the normal way to leave a scope that owns resources.

- Reserve panic for a broken invariant, a violated programmer precondition, or a process-fatal
  condition.
- Name the invariant and the relevant values:
  `panic("queue invariant failed: count exceeds capacity")`.
- Prefer a checked `Result` whenever the caller can respond.
- A panic trace lists every active Foundation frame with package, function, closure, file, line,
  and column. A foreign caller adds a `[native]` boundary frame.

## Destructors

`fn drop(&self) void` releases resources best-effort. It cannot return an error or be called from
source. Avoid panic in a destructor because it skips remaining cleanup. When teardown can fail,
provide an explicit `fn Close($self) Result<void, E>` and let the destructor be the safe fallback.

## Tests for failure paths

- Test the success value and every error variant the caller can observe.
- Test `None`, empty input, a boundary value, and an oversized value separately.
- Assert on the value, not on a rendered message, unless the message is the contract.
- Use `const value = result else error { fail(error) }` in a test to make an unexpected failure
  visible without inventing a panic path in production code.
