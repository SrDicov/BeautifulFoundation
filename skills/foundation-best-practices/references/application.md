# Application declarations: services, actions, machines, workflows

`service`, `action`, `state_machine`, `pipeline`, and `saga` are compiler-parsed declarations.
The compiler checks their static graph and emits ordinary Foundation functions plus versioned
metadata. Runtime behavior comes from `foundation.*` packages, not from hidden reflection.

Use one of these declarations only when it adds a checked invariant. A plain function or struct is
the right answer for ordinary code.

## State machines

A `state_machine` declares a closed state set, typed events, and transitions. The machine value is
an exhaustive enum, so ordinary construction and `match` inspect the state.

```foundation
// Tracks an order through payment or cancellation.
state_machine Order {
    // An order that has been created.
    state Draft

    // An order awaiting payment.
    state Submitted

    // An order with a recorded payment.
    state Paid(receipt i32)

    // An order that was cancelled with a reason.
    state Cancelled(reason String)

    // Submits a draft order.
    on Submit from Draft to Submitted

    // Records a payment on a submitted order.
    on Pay(receipt i32) from Submitted to Paid(receipt)

    // Cancels a draft or submitted order.
    on Cancel($reason String) from Draft, Submitted to Cancelled(reason)
}

fn main() i32 {
    var order = Order.Draft()
    order.Submit() else transition {
        discard transition
        return 1
    }
    print("ok")
    0
}
```

- Each `on Event` generates an edit method returning `Result<void, MachineTransitionError>`.
- A failed transition leaves the machine unchanged. A successful transition drops the previous
  state payload before installing the destination payload.
- A non-copy payload uses a `$parameter` event input because the destination state owns it.
- Handle failure with `else transition { ... }` or `else error { ... }`; the block must exit.
- `foundationc emit-fsm` renders the checked graph as Mermaid or Graphviz. Use `--machine Name`
  when the project has more than one machine.

## Services and actions

A `service` is a final value type with framework lifecycle. An `action` is a typed service method
retained as static application metadata. An action always spells its receiver: `self` observes,
`&self` edits, `$self` consumes. An action outside a service or without a receiver is invalid.

```foundation
import foundation.actions
import foundation.di

// A request to register a new user.
struct RegisterUser {
    name String
}

// A registered user.
struct User {
    name String
}

// Why registration was rejected.
enum RegisterError {
    // The supplied name was empty.
    EmptyName
}

// Stores users.
contract UserStore {
    // Registers one user.
    fn Register(self, command RegisterUser) Result<User, RegisterError>
}

// The accounts service.
@di.Scope(.Singleton)
service Accounts {
    store own UserStore

    // Builds the accounts service with the primary store.
    ctor New(@di.From("primary") $store own UserStore) {
        Accounts { store = store }
    }

    // Registers one user through the store.
    @actions.Name("users.register")
    action Register(self, command RegisterUser) Result<User, RegisterError> {
        self.store.Register(command)
    }
}
```

- A constructor has no receiver. Its owner is the implicit success type, so an infallible
  constructor omits the result and a fallible one writes `Result<E>`.
- A parameter whose type is provided by a service or implemented contract is a dependency. Every
  other parameter is an application-boundary input.
- `@di.Name("name")` names a provider; `@di.From("name")` selects one when a contract has several.
- `@di.Scope(...)` selects the lifetime. `$self` actions require a transient service.
- `@actions.Name(...)` is stable. Key bindings and policies are repeatable attributes.
- Do not hide service state in locals inside an action.
- Do not check generated hosts into the project. Inspect with `emit-app-plan` or `emit-app-host`;
  the compiler derives them from the semantic model.

## Pipelines

A pipeline is a synchronous typed transform chain. Every step is a synchronous function with one
read parameter and a `Result` return. The first parameter matches the pipeline input, each success
type matches the next input, and the final success type matches the declared output. All steps
share one domain error type.

```foundation
import std.text

// Why normalization was rejected.
enum NormalizeError {
    // The input was empty.
    Empty
}

// Rejects empty input and copies the value.
fn Trim(value String) Result<String, NormalizeError> {
    if !value {
        return .Err(.Empty)
    }
    .Ok(text.Copy(value))
}

// Accepts the already trimmed value.
fn Check(value String) Result<String, NormalizeError> {
    .Ok(text.Copy(value))
}

// Normalizes text through the trim and check steps.
pipeline Normalize(source String) Result<String, NormalizeError> {
    step trim using Trim
    step check using Check
}
```

- `retry exponential(max = N)` permits 1 to 1024 total attempts, waits 1, 2, 4, ... ms capped at
  1024 ms, and is valid only on a read step.
- A failed owned result is dropped before the wait.
- A read `String` parameter is a view. Returning it as an owned `String` needs an explicit copy.

## Sagas

A saga requires at least one compensation. Every step receives the same read-only input. Each
non-final step returns `Result<void, E>`; the final step returns `Result<Output, E>`. A
compensation also takes the saga input and returns `Result<void, E>`.

- On failure, only completed steps are compensated, in reverse declaration order. The failed step's
  compensation does not run.
- Compensations run once and do not inherit the step retry policy.
- The callable result expands to `Result<Output, SagaNameFailure>` with `.Step(error)` when all
  compensations succeed and `.Compensation(details)` when they do not.
- Compensation storage is fixed (`[N]E`), so failure does not allocate.
- Panic is fatal and does not trigger compensation.
- Match both `.Step` and `.Compensation`; do not discard compensation details.

## Routes and middleware

- `@web.Route` marks a function or task. The compiler builds the route table and generates typed
  adapters for `@web.Path`, `@web.Query`, `@web.Header`, `@web.Form`, `@web.Body`, and
  `@web.Inject` parameters. There is no runtime reflection.
- A handler returns `web.Response` or `Result<web.Response, E>`.
- `@web.GlobalMiddleware`, `@web.GroupMiddleware`, and `@web.RouteMiddleware` wrap the dispatcher
  through a typed, non-escaping `next` function. Duplicate orders, empty or dynamic group prefixes,
  and a route middleware without a route are compile-time errors.
- Authorization uses `foundation.guard` typed policy attributes. The selected host must prove that
  every route installs its policy and validates external input before domain code runs.

## Build and inspect

```sh
foundationc check <project>
foundationc lint <project>
foundationc emit-app-plan <project> -o plan.json
foundationc emit-app-host <project> -o host.fn
foundationc emit-fsm <project> -o graph.mmd --format mermaid
```
