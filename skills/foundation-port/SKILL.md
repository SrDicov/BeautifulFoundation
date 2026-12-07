---
name: foundation-port
description: >-
  Port code from C, C++, Python, Go, JavaScript, TypeScript, or Rust into idiomatic Foundation
  Language 1 that keeps the original behavior: explicit ownership instead of manual memory,
  Result instead of error codes and exceptions, enums instead of flag ints and magic strings,
  contracts instead of inheritance, and tests that prove the port matches. Use this whenever the
  user asks to port, translate, convert, migrate, or rewrite code in Foundation ("rewrite this in
  Foundation", "what would this look like in Foundation", "move this module to Foundation"), even
  if they do not say "port". Pairs with the foundation-best-practices skill, which covers the
  target code's style.
---

# Foundation port

The goal is the Foundation a Foundation developer would have written to solve the same problem,
with the same observable behavior. A line-by-line transliteration (C with `own` sprinkled on it,
or Python with a stringly-typed error) compiles but keeps every problem the original had and adds
Foundation's ownership model on top. Port the behavior, not the structure.

## 1. Understand the original before writing anything

1. **Read the code and its tests**, and anything that calls it, if you have it.
2. **List the observable behavior**: every public function, its inputs, its outputs, and every way
   it can fail. Include the quiet parts, which are where ports go wrong: ordering of results, how
   ties break, empty input, whitespace and case handling, integer limits, encoding, and what counts
   as an error versus a valid edge case.
3. **Note what is incidental**, meaning things the original only does because of its language:
   manual memory management, out-parameters, `NULL` returns, global mutable state, fixed-size
   buffers, a class that exists only to group functions, exceptions, or duck typing. These do not
   carry over.
4. If the original has a bug or an ambiguity, keep its behavior, flag it in the porting notes, and
   let the user decide. A port is not the place to silently fix things.

## 2. Port the tests first

Translate the original tests into Foundation tests before porting the implementation. The shape is:

```text
test "<original test name>" {
    const actual = candidate(input) else error {
        fail(error)
    }
    expect(actual == expected)
}
```

Keep one Foundation test per original test, with a name that maps back to it. The tests are the
definition of "same behavior". If the original has no tests, write characterization tests from the
behavior list in step 1.

- `foundationc test <package>` compiles each body as an independent native process, continues after
  a failure, checks for live allocations, and returns failure when any test fails.
- Use `expect(condition)`, `fail(value)`, and `pass()` from the prelude.
- Keep setup inside the test body or an ordinary helper.
- Use `@target` for platform-specific tests instead of a runtime branch.

## 3. Design the Foundation API, then implement it

Decide the public types and signatures from the behavior list, not from the original's shape. Then
implement against the ported tests.

### From C and C++

| In the original | In Foundation |
|---|---|
| `malloc`/`free`, `new`/`delete`, create/destroy pairs | `own T`, value types, deterministic field cleanup; a custom `drop(&self) void` for a native resource |
| `NULL` meaning "absent" | `Option<T>` |
| Error codes (`-1`, `ERR_*`), `errno` | `Result<T, E>` with one variant per condition |
| Out-parameters (`int *err_line`, `long *out`) | Return the data in `Ok`; put details in the error variant |
| Flag bitmasks (`FLAG_A \| FLAG_B`) | An options struct with named fields and a `ctor`, or distinct enum variants |
| `char *` plus length | `String` for UTF-8 text; `std.bytes.Bytes` for binary; a slice `[u8]` for a borrowed byte view |
| Pointer plus count, iteration by index | `[T]` read view, `&name [T]` edit view, `for value in sequence` |
| Fixed-size buffers and truncation | Growable standard types; keep the limit only when it is behavior |
| `#define` constants and macros | `const`, enums, and functions; `@target` instead of `#if` |
| Global or static mutable state | A value the caller owns, or an explicit service |
| `strtol` and friends | `Target.From` for numeric conversion; named `Parse` operations for strings |

Do not use `unsafe` or raw pointers unless the port must talk to C through the ABI. Then confine
the raw work to a small module, precede every block with a `SAFETY` proof, and return a safe value.

### From Python

| In the original | In Foundation |
|---|---|
| An exception hierarchy | One error enum per area, one variant per exception class; data attributes become payloads |
| `None` as a value | `Option<T>` |
| Strings used as a closed set (`kind in ("build", "test")`) | An enum, with `Parse` and a renderer for the text form |
| Dicts or classes used as records | Structs with named fields |
| Dict insertion order relied on for output | `std.collections.List<T>` or an ordered structure when order is observable; do not assume an unordered container |
| Duck typing, `isinstance` | Contracts or enums |
| Unbounded `int` | A sized integer chosen on purpose; handle overflow at the boundary |
| `sorted(..., key=...)` | Sort the collected values explicitly; document the tie-break |
| `str.splitlines()`, `strip()`, `isalnum()` | `std.text` operations; check `\r\n`, Unicode, and empty input against the original |
| `try`/`except` around a parse | `Result`, `else error`, or `match` |

### From Go, JavaScript, and TypeScript

- Go `(value, error)` returns become `Result`; `nil` becomes `Option`; interfaces become contracts;
  goroutines and channels become `task`/`spawn`/`Channel<T>` only when the original needs
  concurrency. A Go `error` string becomes a typed error variant, not a `String`.
- JavaScript `null` and `undefined` become `Option`; thrown errors become `Result`; plain objects
  become structs; numbers become a sized integer or `f64` chosen on purpose. A JavaScript
  `Promise` becomes a `task` plus `spawn`/`wait`, not an implicit callback.
- TypeScript unions become enums with payloads; `any` becomes a concrete type or a contract;
  optional properties become `Option`.

### From Rust

- `Result<T, E>` and `Option<T>` map directly; `?` becomes `const value = result else error { ... }`.
- `String` and `Vec<T>` become `String` and `std.collections.List<T>`; a borrowed `&str` becomes a
  plain `String` read parameter.
- `Box<T>` becomes `own T`; `Rc`/`Arc`/`RefCell` usually become an explicit owner plus IDs, or a
  service when the design truly shares.
- `Clone` does not exist as a trait. Copy is structural; a deep copy is an explicit operation such
  as `text.Copy(value)` or a `Copy`-named domain method.
- Traits become contracts; `dyn Trait` becomes a borrowed contract or `own Contract`.
- `#[derive(Debug)]` has no direct equivalent. Design a renderer function when text output is part
  of the contract.

## 4. Keep the port proportionate

Match the original on the inputs it actually receives, and use the Foundation standard library for
the rest.

- **Do not reimplement the source language's runtime.** Use `std.text`, `std.parse`, `std.format`,
  `std.json`, `std.path`, `std.time`, `std.bytes`, and the standard collections. Where Foundation's
  behavior differs only on exotic input, such as non-ASCII whitespace, Unicode digits, or unbounded
  integers, list the difference in the porting notes instead of coding around it.
- **Do not grow the API.** Port the public surface the original has, plus the conventions a
  Foundation caller expects: a canonical `ctor New`, `Len`/`IsEmpty` when the type is a collection,
  an explicit `drop` only when a native resource needs it, and error enums that name the condition.
- **Keep the algorithm unless it is wrong.** Swap in a different algorithm only to fix a real
  problem, such as quadratic behavior on realistic input, and say so in the notes.
- **Check the size.** Count code lines, excluding tests, comments, and docs. A port from C or C++
  usually lands near the original's size. A port from Python or JavaScript usually lands at two to
  three times the original, because types, error enums, and call-site ownership are explicit in
  Foundation. Much more than that usually means one of the habits above.

Differential testing against the original is worth doing, but a few dozen realistic and edge-case
inputs answer the question. A fuzzing harness over millions of inputs usually just finds exotic
divergences that belong in the notes.

## 5. Verify

Run these if `foundationc` is available, and fix everything before reporting:

```sh
foundationc imports --check <package>
foundationc format --check <package>
foundationc lint <package>
foundationc check <package>
foundationc test <package>
```

For a library package, `foundationc package check <package>` is the no-`main` semantic check. Every
ported test must pass. If the original's tests can be run too, run them and compare results on the
same inputs.

## 6. Write the porting notes

Alongside the code, write a short `PORTING.md` that a reviewer can check in a few minutes:

- **API mapping:** a table from each original function or type to its Foundation equivalent.
- **Test mapping:** each original test and the Foundation test that covers it.
- **Deliberate differences:** anything that now behaves differently and why, such as an
  out-of-memory condition that no longer exists, a fixed buffer limit that is gone, a UTF-8
  validation rule that is now explicit, or exotic input where the standard library differs.
- **Preserved quirks:** odd behavior kept on purpose, so nobody "fixes" it by accident.
- **Verification:** which commands you ran and their result, or a plain statement that you could
  not run them.

For the style of the Foundation itself, follow the `foundation-best-practices` skill if it is
installed.
