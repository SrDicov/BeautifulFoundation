# Foundation Code Standard digest

The Foundation Code Standard (FCS) is enforced by `foundationc lint`. It separates mechanical
checks from review policy. A stricter profile never changes program meaning.

## Profiles

- `valid`: the compiler accepts the program; no style findings. Use for generated or deliberately
  unusual source.
- `standard`: default for applications and packages. Stable layout plus the Standard rules.
- `strict`: SDK, public libraries, unsafe boundaries, and framework packages. Adds exported API
  documentation, discard reasons, raw-boundary documentation, comment-density review, and an
  80-column width.

Select in `foundation.package`:

```text
format foundation.package/v1
name example.app
version 1.0.0
language 1
fcs standard
fcs_rule FCS1001 error
source src
```

`foundationc lint <source-or-project>` uses the manifest; `--profile` and `--rule FCS1001=error`
override one invocation. An explicit override can enable a Strict-only rule under Standard.
`valid` always disables style findings.

## Rules

| Rule | Standard | Strict | Meaning |
|---|---|---|---|
| `FCS1001` | 100 columns | 80 columns | Source width; UTF-8 scalar starts count as one, tabs expand to 4 |
| `FCS1002` | Required | Required | Multiline signatures: `(` last, one parameter per line, `)` first on the closing line |
| `FCS2001` | Optional | Required | Explicit `//` documentation for every exported symbol |
| `FCS2002` | Advisory | Required | After 12 comment lines, comments must not outnumber nonblank source lines |
| `FCS3001` | Required | Required | Postfix conditionals use simple condition and value expressions |
| `FCS4001` | Advisory | Required | A discarded `Result` has an adjacent reason comment |
| `FCS5001` | Advisory | Required | A public raw-pointer boundary documents its `SAFETY` contract |
| `FCS6001` | 12 decisions / 4 scopes | 7 decisions / 4 scopes | Function control-flow complexity |
| `FCS7001`–`FCS7004` | Off | Off | `NOTE`, `TODO`, `FIXME`, `SAFETY` markers; configurable |
| `FCS8001` | Required | Required | Match payload bindings start lowercase so they cannot read as variants |

Suppression applies to the next source line only and requires a reason:

```foundation
fn externalSpelling() String {
    // fcs:ignore FCS1001 ABI fixture preserves the external spelling.
    const externalName = "this intentionally exceeds the selected source width for fixture parity"
    externalName
}
```

`FCS9001` reports a malformed suppression, an unknown code, an attempt to suppress `FCS9001`, or a
dangling directive. `FCS9001` cannot be suppressed, disabled, or overridden. Suppressions do not
apply to compiler errors.

## Layout and naming

- Width: 100 (Standard) or 80 (Strict). A multiline signature ends its opening line after `(`,
  puts exactly one parameter per following line, and starts the closing line with `)`.
- Do not keep the first parameter beside `(` after choosing multiline layout, and do not pack
  parameters onto a continuation line.
- Package declarations, locals, parameters, and fields: `lowerCamelCase`. Types and exported
  declarations: `UpperCamelCase`. Acronyms are words except standard names such as `UUID`.
- Primitive machine types are lowercase. `int`, `float`, and width aliases are forbidden.
- Numeric changes use `Target.From(value)`, never arithmetic casts.

## Bindings, results, exits

- `const` unless reassigned or the editable root of an `&` borrow; then `var`. No `let`.
- A tail expression is Standard for the ordinary success result. An explicit `return` is
  Standard for an early exit.
- Every `Result` is returned, matched, unwrapped with `else`, passed to a consumer, or discarded
  with a visible reason. `discard` is also the required spelling for ignored owned values.
- No `try`, `throw`, or implicit propagation. Panic is reserved for broken invariants.

## Conditionals and functions

- Every ordinary `if`, `else`, loop, and branch uses braces. The only braceless form is a
  one-line divergent guard whose body is `return`, `break`, or `continue`, with no `else`.
- Both conditional expression forms are valid; the postfix form requires `else` and simple
  expressions.
- Keep a complete signature on one line when it fits; otherwise use the multiline form above.
- Named arguments follow positional arguments; keep declaration order unless a different order
  materially improves reading.
- Match arms: literal arms before the binding arm for the same variant, guarded arms before the
  unguarded arm, wildcard last, and `_:` only when omitted variants share one policy.

## Ownership at call sites

- Plain is read; `&value` is an exclusive edit loan; `$value` transfers ownership. The call-site
  marker and parameter marker agree.
- `new Type { ... }` / `own expression` creates an owned value. `replace place with value` keeps
  the old value. Direct assignment drops the old value.
- Compound assignment (`+=`, `-=`, `*=`, `/=`, `%=`, `<<=`, `>>=`) has the same edit-loan and
  overflow rules as the expanded form. `String += String` is the only String compound form.

## Comments and documentation

- A contiguous `//` block immediately above a declaration, field, variant, or parameter is
  documentation. `/* ... */` is an implementation note.
- Document contracts, ownership, failure conditions, units, and non-obvious policy. Do not repeat
  the signature. No `@param`, `@return`, or `@throws`.
- Strict requires documentation for every exported type, contract, attribute, function, method,
  field, and enum variant.
- Every unsafe block has an immediately preceding `SAFETY` proof regardless of lint settings.

## Application, concurrency, complexity

- A `pipeline` step is a small synchronous read-only transform returning `Result`; retry only when
  repeating has no hidden external effect, and `max` is the total attempt count.
- A `saga` has at least one compensation; every compensation is idempotent and receives the shared
  input. Match both `.Step` and `.Compensation`.
- An action spells its receiver: `self`, `&self`, or `$self`. Do not hide service state in locals.
- Keep spawned handles in lexical scope and consume or supervise them. A dropped live handle is a
  cancellation and join.
- Control flow fits one screen: 12 decisions or four nested scopes in Standard, seven decisions in
  Strict. The author decides how to split the policy; the linter never asks the formatter to.
- Structs remain final. Public APIs prefer domain types, explicit error values over panic, and
  contracts over state inheritance.
