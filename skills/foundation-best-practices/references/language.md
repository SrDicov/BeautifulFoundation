# Foundation Language 1 digest

A condensed map of the executable language. The full specification is
`docs/language.md` in the Foundation repository and the SDK reference.

## Source and declarations

- UTF-8, `.fn` only. `//` line comments; `/* ... */` nested block comments; no statement
  terminators. Indentation has no meaning; a newline ends an operator that starts the next line.
- Package scope: `package qualified.name`, then file-local `import qualified.name [as alias]`,
  then declarations. A package may appear once per file.
- Declarations: `struct`, `service`, `methods`, `enum`, `contract`, `attribute`, `fn`, `task`,
  `extern c fn`, `state_machine`, `pipeline`, `saga`, `test`.
- Visibility is case: an ASCII uppercase initial exports a package or type member; lowercase or
  `_` keeps it internal. Locals and parameters have no visibility.
- Target selection: `@target(linux|macos|windows|freestanding|hosted)` on package-scope
  declarations. At most one per declaration.

## Bindings and control flow

- `const name = value` immutable; `var name = value` reassigned or editable. `let` is rejected.
- `const value = result else error { ... }` unwraps `Ok`; the block must exit with `return` or
  `panic`. `else { ... }` ignores the payload but destroys it.
- `if`/`while` require `bool`. Braces are required except a one-line divergent guard
  `if !name return .Err(.Empty)`.
- `if condition { } else { }` and postfix `value if condition else fallback` are expressions.
- `for value in sequence`, `for index, value in sequence`, `for &value in sequence`.
- `discard expression` explicitly consumes an ignored owned value or `Result`.
- `return expression`; a tail expression is the result.

## Types

- Machine types: `bool`, `i8`..`i64`, `u8`..`u64`, `f32`, `f64`, `isize`, `usize`, `void`,
  `never`. No `int` or `float`.
- Managed: `String` (immutable UTF-8, byte length, no integer indexing), `UUID`, `Option<T>`,
  `Result<T, E>`, user nominals.
- Ownership constructors: `own T` (exclusive heap owner), `view T` (shared borrow), `edit T`
  (exclusive borrow). Parameters and calls use plain, `&`, `$`.
- `[N]T` fixed inline array; `[T]` read slice; `&name [T]` editable slice. The index type is `usize`,
  and indexing is bounds-checked at runtime.
- Arrays copy only when the element type copies; otherwise the whole value is move-only and
  live elements drop in reverse index order.
- Numeric conversion: `Target.From(value)`. Infallible when every value fits; otherwise
  `Result<Target, NumberError>` with `OutOfRange`, `NonFinite`, `PrecisionLoss`. Arithmetic is
  checked; overflow and division by zero terminate.

## Structs, enums, methods

- Struct fields have no commas: `name Type [= default]`. Literals name every field exactly once:
  `Type { field = value other = value }`.
- A struct containing only copy fields copies. A struct with a `String`, `own`, or custom `drop`
  is move-only.
- Complete destructuring consumes the value: `const Type { field alias as local } = value`.
- Custom destructor: `fn drop(&self) void { ... }`. It cannot return an error or be called
  from source. Declaring it makes the struct move-only. A panic still terminates without unwinding.
- Methods live inline or in `methods Type { ... }` blocks across package files. Receivers:
  `self` read, `&self` edit, `$self` consume.
- Contracts: `contract Name { fn ... }`, `extends` multiple parents, default bodies, and
  `delegate field as Contract` forwarding. Structs are final; no class inheritance.
- Enums: `enum Name { Variant Variant(name Type) Variant(Type) }`. Construct with `Type.Variant`
  or `.Variant` when the expected type is known. `match` is exhaustive. Adding a variant breaks
  consumers that enumerate the old variants. An unguarded wildcard covers the new case.
- Match arms: `Variant: expression`, `Variant(binding):`, `Variant(literal):`, `Variant if guard:`,
  `_:`. Literal arms precede binding arms; wildcard last; a guarded arm is not exhaustive.

## Functions, generics, closures

- `fn Name(params) Result { ... }`, `fn name<T>(...)`, constraints `T Contract`,
  `T transferable`, `T transferable Contract`.
- Function types preserve modes: `fn(T) R`, `fn(&T) R`, `fn($T) R`, and
  `transferable fn(...) R`.
- Closures: `fn(value) capture(factor) { ... }`; every outer read is listed. `capture($owned)`
  transfers, `capture(&editable)` loans. Anonymous types may be omitted only with a complete
  expected function type.
- Recursive generic calls must preserve type arguments; polymorphic recursion is rejected.

## Builtins

- `print(value String) void`, `len(value) usize`, `panic(message String) never`.
- `sizeOf<T>() usize`, `alignOf<T>() usize`, `offsetOf<T>("Field") usize` for `@layout(c)`.
- Raw memory (`unsafe`): `addressOf`, `volatileRead`, `volatileWrite`, `pointerFromAddress`,
  `pointerAddress`, `copyMemory`, `setMemory`, `null<P>`, `pointerCast<P>`, `isNull`,
  `cString("literal")`, `syscall` (Linux).
- Empty test: `!value` for `String` and collections with `IsEmpty`.

## Tasks and application declarations

- `task name(params) Result { ... }`; `spawn call` returns `Task<T>`; `$handle.wait()`.
- `Channel<T>`, `Sender<T>`, `Receiver<T>`; `select` with operation branches, `timeout`,
  `else error`.
- `state_machine`, `pipeline`, `saga`, `service`, `action`, `ctor`, and typed `attribute`
  declarations. These are compiler-parsed; the runtime behavior lives in `foundation.*`.
- `test "name" { ... }` is an independent process.

## C ABI and freestanding

- `extern c fn name(params) result as symbol` imports without a body, exports with one.
- Safe ABI: fixed-width integers, `isize`, `usize`, `f32`, `f64`, `bool`, `void`, `String`
  (borrowed in, transferred out), and `@layout(c)` structs by value.
- `@layout(c)` structs allow machine scalars, raw pointers, direct C function pointers, fixed
  arrays, and nested C layouts. `@packed`, `@align(N)`, `@bits(W)`, `@flexible`, `union`.
- `unsafe { ... }` for raw pointer construction, arithmetic, dereference, slice storage, and
  unsafe native calls. Every block is preceded by `// SAFETY: ...`.
- Freestanding rejects `main`, tasks, channels, `select`, `@blocking`, `@callback`, and retry
  policies; only a small standard subset is available; allocation, panic, output, and context
  go through five C hooks.
