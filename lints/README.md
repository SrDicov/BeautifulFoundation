# Foundation Code Standard lints

`foundationc lint` enforces the Foundation Code Standard (FCS) directly; there is no separate
linter binary or plugin. Select a profile in `foundation.package`, then run the command:

```sh
foundationc lint .
```

The three profiles are `valid`, `standard` (the default), and `strict`. Strict is the right choice
for the SDK, public libraries, unsafe boundaries, and framework packages. It adds exported API
documentation, discard reasons, a SAFETY contract on public raw-pointer boundaries, comment-density
review, and an 80-column width.

## Drop-in profile

Copy the block in [`fcs.package`](fcs.package) into your manifest. It selects Strict and raises the
enforced rules to errors, so CI fails on the first finding:

```text
fcs strict
fcs_rule FCS1001 error
fcs_rule FCS1002 error
fcs_rule FCS2001 error
fcs_rule FCS2002 error
fcs_rule FCS3001 error
fcs_rule FCS4001 error
fcs_rule FCS5001 error
fcs_rule FCS6001 error
fcs_rule FCS8001 error
```

An explicit override applies to one invocation, for example
`foundationc lint . --rule FCS1001=error`. `valid` still runs parsing, type checking, ownership
analysis, and package validation; it disables only style findings.

## Rules

| Code | Rule | Standard | Strict |
| --- | --- | --- | --- |
| `FCS1001` | source width | 100 columns | 80 columns |
| `FCS1002` | multiline signature layout | required | required |
| `FCS2001` | exported API documentation | optional | required |
| `FCS2002` | comment density | advisory | required |
| `FCS3001` | simple postfix conditionals | required | required |
| `FCS4001` | discarded `Result` reason | advisory | required |
| `FCS5001` | public raw-boundary `SAFETY` contract | advisory | required |
| `FCS6001` | function control-flow complexity | required | lower threshold |
| `FCS7001` | `NOTE` marker | off | off |
| `FCS7002` | `TODO` marker | off | off |
| `FCS7003` | `FIXME` marker | off | off |
| `FCS7004` | `SAFETY` marker | off | off |
| `FCS8001` | upper-case match payload binding | required | required |

The `FCS7001` through `FCS7004` markers are recognized but off by default; enable one with
`fcs_rule FCS7002 warning`.

## Suppress one line

```foundation
fn externalSpelling() String {
    // fcs:ignore FCS1001 ABI fixture preserves the external spelling.
    const externalName = "a deliberately wide line"
    externalName
}
```

The reason is mandatory and the directive suppresses exactly the following line. An empty reason, a
dangling directive, an unknown code, or an attempt to suppress `FCS9001` reports `FCS9001`, which is
never configurable.

## Proof

[`check/`](check) is a fixture package with one `// expect: FCSxxxx` marker per finding.
[`../scripts/check-lints.sh`](../scripts/check-lints.sh) runs `foundationc lint` on it and fails when
a recommended rule does not fire, when a marker does not match, or when the fixture reports an
unexpected finding.
