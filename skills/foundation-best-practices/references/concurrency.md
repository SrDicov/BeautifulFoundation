# Tasks, cancellation, channels, and executors

Concurrency is explicit. There is no `async`, no `await`, no detached work, and no implicit
thread. A `task` is a typed suspendable function; `spawn call` enqueues it on the active Foundation
executor and returns an owned `Task<T>`.

Tasks, channels, `select`, `@blocking`, and `@callback` require a hosted target. A freestanding
package rejects them with `FDN2186`, `FDN2187`, or `FDN2188`.

## Tasks and handles

```foundation
task add(left i32, right i32) i32 {
    left + right
}

fn main() i32 {
    const pending = spawn add(1, 2)
    const value = $pending.wait()
    print("ok")
    value
}
```

- `$handle.wait()` transfers and consumes the handle, drives or suspends until completion, and moves
  the result exactly once. A second wait is a use-after-move.
- Dropping a live handle requests cancellation and joins. It is not silent detachment.
- To outlive the lexical scope, transfer the handle to an explicit supervisor
  (`foundation.worker.Supervisor.Start`) or a pool. Do not invent detached work.
- A task parameter cannot borrow from its caller. A move-only parameter such as `Sender<T>` or
  `Receiver<T>` uses `$`; otherwise the compiler reports `FDN2165`.
- Multiple observers need an explicit `SharedTask<T>` abstraction, not a cloned handle.

## Cancellation

Cancellation is an observation, not an exception, timeout, channel close, or operation error.

- Keep a `std.concurrent.CancellationSource` at the owning scope.
- Move a fresh `Cancellation` token into each task with `source.Token()`; the source stays behind.
- `Cancel()` requests cancellation for every token. `IsRequested()` also observes structured
  cancellation from dropping a live task handle.
- A task that checks its token can return a typed `.Cancelled` error. Do not map cancellation to
  `panic`.

## Channels

`channel<T>(capacity)` returns a move-only `Channel<T>` pair. A zero capacity is a rendezvous; a
positive capacity is a bounded FIFO. `Sender<T>` and `Receiver<T>` are directional. Only
`Sender<T>` clones, because multiple producers preserve one FIFO transport; multiple receivers
would introduce competing consumption.

```foundation
import std.concurrent

task produce($sender Sender<String>) Result<void, ChannelError> {
    const sent = sender.send("ready")
    sent
}

task consume($receiver Receiver<String>) Result<String, ChannelError> {
    const received = receiver.receive()
    received
}

fn main() i32 {
    const Channel { sender receiver } = channel<String>(0)
    const consumer = spawn consume($receiver)
    const producer = spawn produce($sender)
    const value = $consumer.wait() else error {
        discard error
        return 1
    }
    // The consumer's value proves the producer delivered.
    discard $producer.wait()
    print(value)
    0
}
```

- `send` and `receive` are suspension points inside a task and return `Result`.
- A successful send transfers the payload once. A failed send consumes and drops it.
- `ChannelError.Closed` means the opposite endpoint disappeared; `ChannelError.Cancelled` means
  structured cancellation. `Timeout` belongs to `select`.
- A failed or cancelled complete write may have reached the peer; close that half instead of
  retrying blindly.
- Channel payloads cannot contain borrowed values.

## `select`

`select` evaluates endpoint expressions once, waits until a branch is ready, and chooses the first
ready branch in source order. A timeout branch is eligible only when no operation completed before
its deadline. The mandatory `else error` branch handles `Closed` and `Cancelled`; timeout is a
separate branch.

```foundation
import std.concurrent

task consume(
    $messages Receiver<String>,
    $stopped Receiver<void>
) Result<void, ChannelError> {
    while true {
        select {
            const message = messages.receive(): print(message)
            stopped.receive(): return .Ok
            timeout 5.seconds: return .Err(.Timeout)
            else error: return .Err(error)
        }
    }
    return .Ok
}
```

Literal durations use `seconds`, `milliseconds`, `microseconds`, or `nanoseconds`. A dynamic
timeout is a `u64` nanosecond value evaluated once; deadline addition saturates.

## Executor transfer

- A value crosses an executor boundary only when its type is structurally transferable.
- `transferable fn(P) R` proves that the hidden closure environment is transferable. A view or
  edit capture is rejected.
- `T transferable` on a generic function requires every concrete type argument to pass the same
  check.
- A custom-drop struct needs `@concurrent.Transferable()` and every field is still checked.
- Borrows, slices, contract values, task handles, and unmarked custom-drop structs report
  `FDN2185`.
- `foundation.worker.Pool` is the explicit parallel boundary. `Start(spawn work(...))` requires a
  direct `spawn` expression. `Shutdown` drains and joins; `Cancel` requests cancellation first.

## Blocking and callback native work

- A potentially blocking C call is a bodyless `extern c fn` with bare `@blocking`. The call is a
  suspension point and is valid only as a standalone binding or `discard` inside a task.
- A callback-based native operation uses `@callback` (optionally `@callback(cancel = symbol)`) and
  completes the opaque reactor operation exactly once, including after cancellation.
- Do not block the executor with an ordinary function. Do not hide a suspension inside one.
- A blocking call copies ABI-safe arguments into the task frame and resumes on the owning executor.
  Structured cancellation cannot stop arbitrary foreign code; the frame stays alive until the
  native call returns.

## House rules

- Keep every spawned handle in lexical scope and consume or supervise it.
- Keep cancellation state at the owner, not in a global.
- Do not use a channel close as a cancellation signal, and do not use cancellation as an operation
  error.
- Batch work rather than suspending once per item.
- Test cancellation and closed-channel paths; they are behavior, not noise.
