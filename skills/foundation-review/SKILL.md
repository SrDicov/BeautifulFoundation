---
name: foundation-review
description: >-
  Review existing Foundation Language 1 code for ownership, Result handling, API design,
  contracts, concurrency, C ABI safety, and FCS compliance, and produce a prioritized report
  where every finding cites the rule it breaks and gives a concrete fix. Use this whenever the
  user asks to review, audit, critique, grade, or "check" Foundation code, a package, a .fn file,
  a diff, or a pull request, or asks what is wrong with their Foundation code or how to make it
  more idiomatic, even if they do not say "review". Pairs with the foundation-best-practices
  skill, which covers writing new code.
---

# Foundation review

Review Foundation code against the same rules the `foundation-best-practices` skill uses for
writing it, and report what to change. The output is a review, not a rewrite: the reader decides
what to fix. Only rewrite code when the user asks for that.

## 1. Decide the scope

- **What to read.** Review exactly what the user pointed at: a file, a package, a workspace, or a
  diff. For a diff, review the changed lines and anything they break, not the whole file.
- **Library or application.** A package with exported API and no `main` is a library; hold it to
  the API rules strictly. An executable or application package gets the direct-simplicity rules
  instead. Say which you assumed at the top of the report.
- **The FCS profile** from `foundation.package`: `valid`, `standard` (default), or `strict`.
  Strict is the norm for the SDK, public libraries, unsafe boundaries, and framework packages.
- **The target and SDK version**, so you do not recommend a feature the project cannot use.
  Freestanding packages cannot use tasks, channels, `select`, `@blocking`, or `@callback`.
- **Frameworks.** If the package imports `foundation.*`, check the application declarations
  (`service`, `action`, `state_machine`, `pipeline`, `saga`, routes) as typed graphs, not as
  ordinary functions with metadata attached.

## 2. Run the tools first, if you can

If `foundationc` is available, run these from the package or workspace root and fold the results
into the report:

```sh
foundationc imports --check <package>
foundationc format --check <package>
foundationc lint <package>
foundationc check <package>
foundationc test <package>
```

For a library package, `foundationc package check <package>` is the no-`main` semantic check. If
`foundation-mcp` is available, `foundation-mcp verify <package>` is an additional independent
check.

- Do not paste raw compiler output. Group repeated findings into one, and rank real defects above
  style.
- A lint finding is a defect, not noise. `FCS9001` is always an error.
- If the tools are unavailable, say so and review by reading.

## 3. What to look for, in priority order

Work through these in order. The first two categories are where real bugs live.

**Correctness and soundness**

- Ownership: a use after `$` transfer, a read while an edit loan is live, a borrow stored in a
  field or returned, a moved place used on only one branch, or an outer owner left moved after a
  loop.
- Cleanup: an owned value that leaks, a `Result` dropped without `discard`, a custom `drop` that
  panics or can fail, or a destructor that is the only teardown for an operation that can fail.
- Arithmetic: an unchecked conversion disguised as arithmetic, a shift count outside the type
  width, a signed shift that assumes logical behavior, or a numeric narrowing that should be
  `Target.From`.
- Arrays and slices: an index that is not `usize`, a bounds assumption, a fixed size that silently
  truncates, or an owned element moved out of an array.
- Unsafe: an `unsafe` block without an immediately preceding `SAFETY` proof, a raw pointer that
  outlives its place, a misaligned packed field borrowed with `&`, a union field read outside
  `unsafe`, or a safe function that can cause undefined behavior.
- Concurrency: a borrowed task parameter (must be owned or `$`), a dropped live task handle that was
  meant to detach, a channel payload containing a borrow, a blocking call outside a task, or a
  `@callback` that can complete more than once.
- Application graphs: a state transition that can leave a partially updated payload, a fallible
  constructor that returns a partially initialized service, a `$self` action on a scoped or
  singleton service, or a saga that compensates the failed step.

**Error handling**

- A `Result` that is ignored, replaced by an assignment, or consumed without a visible reason.
- An error flattened to `String`, losing the field, path, offset, or code the caller needs.
- `panic` used for expected input or recoverable I/O; a panic that names no invariant or values.
- `else` used on an `Option`, or an `Option` modeled as a sentinel `-1`, `""`, or zero handle.
- A fallible constructor written as an infallible one.

**API design** (strict for libraries)

- Public fields that carry an invariant, or a native handle exposed instead of a Foundation value.
- A `bool` mode parameter, a raw bitmask, or several primitive parameters that should be a named
  struct; note this as design advice unless FCS actually flags it.
- A contract used once, a contract with a `$self` default, or a hand-written delegation that
  `delegate field as Contract` already expresses.
- A generic constrained by a contract when a concrete type or a borrowed contract is enough; or an
  `own Contract` introduced for convenience instead of heterogeneous owned storage.
- Exported enums treated as open when adding a variant would break consumers.
- A `Result` return that hides a success-only contract; or a getter shape that ignores the standard
  `Len`/`IsEmpty`/`Name` convention.

**Idiom and clarity**

- A `match` that is not exhaustive, a literal arm after a binding arm, a guarded arm assumed to
  establish exhaustiveness, or a wildcard that hides distinct policy.
- Braces omitted from an ordinary `if`, `else`, or loop; a braceless guard that is not exactly one
  line and divergent.
- Check-then-unwrap, a nested `match` that a binding arm would clarify, or a block expression that
  hides work inside an `if`.
- A string built with repeated `+` or `+=` instead of `std.text.Builder`; a primitive rendered by
  hand instead of `std.format`.
- A `HashMap`-like ordering assumption. Foundation's standard collections preserve the order they
  document; do not invent a different one.
- A field default that is not valid for every construction path.

**Documentation and tests**

- Exported types, contracts, attributes, functions, methods, fields, and variants without docs
  under Strict (`FCS2001`).
- Under Strict, only exported declarations need docs: package-private functions and locals do not.
  Say so when reporting `FCS2001` so the fix stays scoped to the public surface.
- Docs that repeat the signature instead of stating ownership, failure, units, or policy.
- Missing failure-path tests, tests that only restate constants, or tests coupled to a rendered
  message that is not the contract.
- A platform branch in a test body where `@target` would select the test.

The `foundation-best-practices` skill and its `references/` folder hold the full rules and their
reasoning. Read the relevant reference when a finding needs a rule you are unsure of.

### High-signal checks

These are common in small packages and are easy to drop when the review focuses on bugs. Run them
explicitly before writing the report; if the pattern is present, it must appear in the report:

- A `bool` parameter that selects behavior. Report it under **Consider**, and state that it is
  design advice, not an FCS finding.
- A string grown by repeated concatenation, such as appending in a loop. Recommend
  `std.text.Builder` with an explicit `Finish` error path when that avoids repeated allocation.
  A simple concatenation is fine.
- An exported declaration without docs under Strict. Report each, and say that package-private
  declarations do not require docs so the fix stays on the public surface.
- A numeric boundary written as a bare literal in a range check. Report it under **Consider**.
- `else error { discard error ... }` where the payload is unused: the plain `else { ... }` form is
  clearer.

A fix must not keep the smell it reports. A finding that recommends a fallible `report` but leaves
`text +=` inside the fixed code is incomplete; name the builder change in the same finding.

## 4. Write the report

Use this structure:

~~~markdown
# Foundation review: <what was reviewed>

<One paragraph: what the code does, library or application, FCS profile, overall verdict, and the
single most important thing to fix. Say whether the Foundation tools ran.>

## Must fix
### 1. <Short title> (`src/file.fn:42`)
**Rule:** <FCS code, language rule, or named design rule>
**Problem:** <what is wrong and the concrete consequence, one or two sentences>
**Fix:**
```foundation
<the smallest code change that fixes it>
```

## Should fix
### 2. ...

## Consider
### 3. ...

## What's already good
- <2 to 4 specific things the code does well>
~~~

How to sort findings:

- **Must fix** means a bug, a soundness hole, a reachable panic, a data-loss path, an ownership
  violation, or an API mistake that becomes a breaking change once published.
- **Should fix** means it works but violates a rule with a real cost: worse error messages, harder
  testing, a confusing API, or a missed FCS profile requirement.
- **Consider** means style, naming, and polish.

Rules for each finding:

- **Cite a location** as `file:line` for every finding (write `whole file` when there is no single
  location, such as missing tests), and cite the rule: an FCS code such as `FCS4001`, a language
  rule such as "Result is must-use", or a named design rule. A reader should be able to look it up.
- **Show the fix as code**, kept to the lines that change. Do not rewrite whole functions.
- **Group repeats.** One finding for "six discarded Results without a reason", listing the lines,
  rather than six findings.
- **Respect intent.** If something looks deliberate, such as a documented quirk or a comment
  explaining it, mention it under Consider with the trade-off. Do not mark it Must fix.
- **Keep it proportionate.** For a short file, five to ten findings is plenty. Do not pad the list,
  and do not hide a real bug among style nits. Still cover every High-signal check that is present;
  do not drop one to keep the list short.
- **"What's already good" is required.** It tells the author what to keep and makes the rest
  credible.

## 5. Offer the lints

If the package has no `fcs` directive, or uses `fcs valid`, end the report by suggesting the
profile and the BeautifulFoundation lint settings (`lints/fcs.package` and `lints/README.md` in
this repository). `foundationc lint` makes the mechanical findings automatic:

- `FCS1001` source width.
- `FCS1002` multiline signature layout.
- `FCS2001` exported API documentation under Strict.
- `FCS4001` discarded `Result` reason under Strict.
- `FCS5001` public raw-boundary `SAFETY` contract under Strict.
- `FCS6001` control-flow complexity.
- `FCS8001` upper-case match payload binding.

Name two or three findings from this review that the linter would have caught.
