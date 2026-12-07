# C ABI, raw memory, unsafe, and freestanding

The C boundary is explicit. A declaration either imports a C symbol (no body) or exports a
Foundation implementation through one (body). Native headers, libraries, and link options belong
in `foundation.package`, not in source.

## `extern c`

```foundation
// Maps the C file status struct.
@layout(c)
struct FileStatus {
    // Device identifier.
    Device u64

    // File mode bits.
    Mode u32

    // Short file name.
    Name [16]u8
}

extern c fn nativeAdd(left i32, right i32) i32 as foundation_native_add

// Doubles a value through the C ABI.
extern c fn FoundationDouble(value i32) i32 as foundation_double {
    value * 2
}
```

- The name after `as` is the C symbol and must be unique across the project. It cannot be a C11 or
  C++20 keyword, `main`, a name starting with `_`, or a name starting with `fdn_`. The `fdn_`
  namespace belongs to generated code and the runtime.
- A bodyless declaration imports. It may be repeated for one symbol only when every declaration has
  identical parameter and result types.
- A declaration with a body exports. An uppercase Foundation name publishes the symbol in Package
  Interface IR, generated headers, and shared-library export lists. A lowercase name is a
  package-private native entry.
- `extern c` cannot be `main` or generic, and is valid only at package scope.
- A variadic import ends with `...` after at least one fixed parameter. Every call is unsafe and
  applies C default argument promotions.
- `@blocking` marks a bodyless import that may block an OS thread. It is bare, has no parentheses,
  and is valid only as a standalone binding or `discard` inside a task.
- `@callback` marks a bodyless import that starts an asynchronous operation. The Foundation
  declaration returns `i32`; the C start symbol returns `void` and receives the ABI-safe arguments
  plus an opaque `fdn_reactor_operation *`. `@callback(cancel = symbol)` adds cancellation.

## Safe ABI surface

- Fixed-width integers map to `intN_t` / `uintN_t`; `isize` to `intptr_t`; `usize` to `size_t`;
  `f32`/`f64` to `float`/`double`; `bool` to C `bool`; `void` to C `void`.
- A plain `String` parameter is `const fdn_string *`. The pointer, the value, and its bytes are
  borrowed for the call. Native code must not retain, mutate, or free them.
- A `String` return transfers one `fdn_string` by value. `owned = 0` is process-lifetime static
  storage; `owned = 1` is `fdn_alloc` storage that the receiver releases once with
  `fdn_string_drop`.
- `&` on a machine scalar, `&String`, or `&NativeStruct` is an exclusive call-scoped C pointer.
  A plain `NativeStruct` argument is a read-only call-scoped pointer.
- Other owned values, arrays, slices, by-value structs, enums, contracts, generic functions, and
  methods do not cross yet.
- `extern c fn(P) R` is a direct C function pointer: copyable, no Foundation environment, and valid
  in checked C layouts. Only a named `extern c` function initializes it.

## `@layout(c)` and friends

`@layout(c)` on a non-generic struct lays out fields exactly as the matching C struct. Every field
must have a C representation: machine scalar, raw pointer, direct C function pointer, fixed array,
another `@layout(c)` struct, or a checked C-layout struct. A `@layout(c)` struct cannot be a
service or declare a custom drop.

- `@packed` removes padding and gives alignment 1.
- `@align(N)` raises alignment to a power of two no larger than 8192.
- `@flexible` marks a last `[0]T` field as a C flexible array member.
- `@bits(W)` declares a C bitfield of `W` bits on a fixed-width integer field.
- `union Name { ... }` requires `@layout(c)`. Every field starts at offset 0. Writing is safe;
  reading any field, including through a borrow, compound assignment, or `replace`, requires
  `unsafe`.
- A misaligned field of a packed struct can be read and written, but not borrowed with `&`, used
  as a receiver, or iterated; copy it into a binding first.
- `sizeOf<T>()`, `alignOf<T>()`, and `offsetOf<T>("Field")` inspect C layouts. `offsetOf` accepts
  dotted paths and unions; it rejects bitfields.

## Raw pointers and `unsafe`

Raw pointer types are `*T` and `*const T`; `*void` and `*const void` are opaque and cannot be
dereferenced or used for arithmetic. `null<P>()`, pointer arithmetic, dereference, slice
`.pointer`, `pointerCast<P>`, and unsafe native calls require an `unsafe { ... }` block.

```foundation
// Applies a value through a raw pointer.
//
// SAFETY: caller supplies a live, aligned pointer for this call.
extern c fn FoundationApply(value *const i32) i32 as sample_apply {
    // SAFETY: caller supplies a live, aligned pointer for this call.
    unsafe {
        return *value
    }
}
```

- Every unsafe block has an immediately preceding `// SAFETY:` proof. The compiler requires it.
- State why the pointer is live, aligned, in bounds, and exclusively borrowed.
- Keep the block as small as possible and return a safe value from it.
- `addressOf(place)`, `volatileRead`, `volatileWrite`, `pointerFromAddress`,
  `pointerAddress`, `copyMemory`, `setMemory`, and `syscall` are the raw-memory builtins.
- `cString("literal")` produces a process-lifetime `*const u8`.
- `unsafe` does not disable type checking, ownership, Result must-use, or target checks.
- No managed pointer crosses the ABI. Wrap a native handle in an owned Foundation type whose
  `drop` releases it, and check for null at the boundary.

## Data symbols

- `extern c var name T as symbol` imports a C global.
- `export c const name T as symbol = value` exports read-only data.
- `export c var name T as symbol = value` exports a mutable global.
- `T` must have a C representation.
- Reading or writing an imported or exported `var` is valid only in `unsafe`. An exported `const`
  is readable anywhere and cannot be assigned.
- `@threadlocal` gives a data symbol one instance per thread. `@section("name")` places an export
  in a named object section.
- The initializer of an export is evaluated at compile time and is restricted to literals,
  `null`, `cString`, an `extern c fn` name, a fixed array literal, or a struct literal.

## Build, header, and PII

```sh
foundationc emit-c-header <project> -o foundation_abi.h
foundationc emit-pii <project> -o package.pii.json
foundationc build-library <project> -o out --kind static
foundationc package export <project> -o out --format rust
```

- `emit-c-header` writes C11 with C++ linkage guards.
- `build` and `run` accept `--native` C sources or compatible objects. Native sources see the
  generated header as `foundation_abi.h`.
- Package Interface IR records the checked C boundary, ownership, layouts, callbacks, and locked
  foreign provenance. `zig`, `rust`, `go-cgo`, `go-dynamic`, and `vala` generators consume it.
  Union and bitfield layouts are C-only for now.
- `foundation/library.h` publishes Foundation library ABI 1.

## Freestanding

The `freestanding` target builds a static library with no entry point and no host services. The
integrator provides five hooks:

```c
fdn_context *fdn_hook_context(void);
void *fdn_hook_alloc(size_t size);
void fdn_hook_free(void *value);
_Noreturn void fdn_hook_panic(fdn_string message, const fdn_panic_location *location);
void fdn_hook_write(const char *data, size_t length);
```

- No `main`; roots are C ABI exports.
- Tasks, `spawn`, `Task`, channels, `select`, `@blocking`, and `@callback` are rejected.
- A workflow retry policy may permit only one attempt.
- Only `std.prelude`, `std.text`, `std.align`, `std.path`, `std.pattern`, and `std.json` may be
  imported.
- `UUID.NewV4` and `UUID.NewV7` require a hosted target.
- `usize` and `isize` literals must fit 32 bits.
- Allocation, panic, output, and context go through the hooks. No hook may call Foundation code or
  another `fdn_` function, except that the panic hook may reinitialize another context.
