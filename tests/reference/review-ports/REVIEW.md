# Review: example.ports

Strict FCS profile. Tools run: `foundationc lint`, `foundationc check`, `foundationc test`.
Source files were not modified.

## Must fix

### 1. Discarded Result without a reason — FCS4001

`src/main.fn:46` — `discard load("8080")` drops a `Result` and gives no reason. Under Strict
that is FCS4001. Handle it, or state why discarding is safe:

```foundation
const port = load("8080") else error {
    discard error
    return 1
}
discard port
```

### 2. Panic on ordinary input — language rule: no panic for expected failure

`src/main.fn:20` — `panic("port out of range")` turns a normal out-of-range value into a fatal
path. Add a typed variant and return it:

```foundation
enum PortError {
    Missing
    NotNumeric
    OutOfRange(value i32)
}

if value < 1 || value > 65535 {
    return .Err(.OutOfRange(value = value))
}
```

### 3. String error loses the condition and the value

`src/main.fn:25` declares `Result<i32, String>`, and `src/main.fn:27` returns
`.Err("invalid port")`. A string collapses every failure into one untyped message and drops the
failing value. Replace it with the `PortError` enum above and propagate the variant, keeping the
rejected port in the `OutOfRange` payload.

### 4. Missing exported documentation — FCS2001

`src/main.fn:6` exports `enum PortError` without documentation; `src/main.fn:7` and
`src/main.fn:8` export the `Missing` and `NotNumeric` variants without documentation. Strict
reports FCS2001 for each. Add a short doc comment to the enum and each variant:

```foundation
// Why a port string was rejected.
enum PortError {
    // The input was empty.
    Missing

    // The input was not a number.
    NotNumeric
}
```

The package-private functions (`parsePort`, `load`, `report`) do not require documentation under
Strict, so no FCS2001 applies to them.

## Should fix

### 5. Boolean mode parameter

`src/main.fn:32` — `report(configured String, verbose bool)` hides a mode behind a `bool`.
Callers read `report(value, true)` with no clue what `true` means. Prefer an enum
(`Detail.Brief` / `Detail.Verbose`) or two functions. This is design advice, not an FCS finding.

### 6. Repeated String concatenation

`src/main.fn:38` and `src/main.fn:40` build the report with `text += ...`, allocating on every
step and leaving no explicit failure path. Use `std.text.Builder` and check `Finish`'s error, or
construct the string once so the allocation and the failure point are obvious.

## Consider

- Group the port rules (accepted range, canonical decimal form) next to `PortError` so the
  contract and the tests stay together.
- Add a test for the exact boundaries `1` and `65535`; the current package has no tests.

## What's already good

- The accepted range `1..=65535` is correct and checked in one place.
- `parsePort` uses `Result` and the `else` propagation instead of an out-parameter.
- The code is dependency-free, uses `std.parse` and `std.format`, and contains no `unsafe` or raw
  pointers.
- `foundationc check` passes; the only lint findings are the FCS2001 and FCS4001 items above.
