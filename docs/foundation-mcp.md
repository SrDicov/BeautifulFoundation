# Use Foundation with a coding agent

The Foundation SDK ships `foundation-mcp`, a local MCP server that speaks newline-delimited
JSON-RPC over standard input and output. It works with any client that can launch a local stdio
server, and it reads the reference pages, project templates, and verification tools from the SDK it
was installed with. `foundationc` is the compiler, formatter, and linter the server calls.

## Connect the SDK

Put the SDK's `bin` directory on `PATH` and run:

```sh
foundation-mcp config
```

Add the returned command and arguments to the client's local MCP server configuration, using
`foundation` as the server name. For a client that accepts a command directly, use the same command
with the `stdio` argument.

The server exposes these tools:

| Tool | Arguments | Behavior |
| --- | --- | --- |
| `sdk_check_update` | none | Check for a newer stable SDK and read its release notes. |
| `reference_search` | `query` | Search headings in the bundled reference. |
| `reference_read` | `path`, optional `heading` | Read a reference page or one of its sections. |
| `project_init` | `path`, `name`, `kind` | Create an application or library in a new directory. |
| `project_layout` | `path` | Read the source and test roots and the active FCS profile. |
| `project_verify` | `path` | Run the compiler and FCS checks with the SDK. |

Give the server an absolute path when the client and the shell use different working directories.
Set `FOUNDATION_MCP_OFFLINE=1` in the server environment to disable the startup release check.

## Create and verify a project

```sh
foundation-mcp init ./order example.order application
cd order
foundation-mcp verify .
foundationc test .
```

Use `library` as the last argument for a library. Both templates declare `language 1`, select
`fcs strict`, generate a lock for the current host, and include `src/`, `tests/`, a short
`AGENTS.md`, and a GitHub Actions workflow. The manifest's `source` and `test_source` entries tell
the compiler where to look; an existing project keeps its own FCS profile.

The generated application contains a typed `Order` state machine:

```foundation
package example.order

// Tracks an order until payment.
state_machine Order {
    // An order that has been created.
    state Draft

    // A submitted order awaiting payment.
    state Submitted

    // An order with payment recorded.
    state Paid

    // Submits the draft.
    on Submit from Draft to Submitted

    // Records payment.
    on Pay from Submitted to Paid
}
```

## Change the order workflow

Ask the agent to add a `Cancelled` state and a `Cancel` transition from `Submitted`, plus a test
that submits a draft and then cancels it. Verify and run the tests:

```sh
foundation-mcp verify .
foundationc test .
```

Both commands should pass. The updated machine is ordinary typed Foundation:

```foundation
package example.order

// Tracks an order until payment or cancellation.
state_machine Order {
    // An order that has been created.
    state Draft

    // A submitted order awaiting payment.
    state Submitted

    // An order with payment recorded.
    state Paid

    // A cancelled order.
    state Cancelled

    // Submits the draft.
    on Submit from Draft to Submitted

    // Records payment.
    on Pay from Submitted to Paid

    // Cancels a submitted order.
    on Cancel from Submitted to Cancelled
}
```

## Watch the checks respond

Two deliberate mistakes show the compiler and the linter responding:

1. Change the transition destination to `Canceled` while the state is named `Cancelled`.
   `foundation-mcp verify .` reports `FDN1210` for the unknown state.
2. Restore the destination and remove the documentation comment above `Order`. Verification now
   reports `FCS2001` for the undocumented exported state machine.

Restore both before committing. `foundationc` writes findings to standard error and returns 1 when
a finding exists; `foundation-mcp verify` reports the same codes.

## Where the skills fit

`foundation-best-practices` covers the language rules the agent needs while editing the generated
project. `foundation-review` produces a prioritized report for a finished change, and
`foundation-port` moves code from another language. The drop-in FCS profile in
[`lints/fcs.package`](../lints/fcs.package) matches the Strict profile the starter uses.
