---
tags: [foundation-best-practices, foundation, concurrency, cancellation]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Create a Foundation package named `example.pipeline` in the current directory. It needs one
public function, `SumRange(count i32) Result<i32, PipelineError>`, that sums the integers from 1
through `count` across a bounded channel.

- Use a `task` producer that sends each number on a `Sender<i32>` and a `task` consumer that drains
  a `Receiver<i32>` and accumulates the total.
- Start both tasks with `spawn` and let `$handle.wait()` consume each handle exactly once.
- Use a `channel<i32>` with a small nonzero capacity; do not replace it with a shared mutable
  counter.
- Pass a `concurrent.Cancellation` token into the consumer. If cancellation is requested, return
  `PipelineError.Cancelled`; do not panic.
- When the producer finishes and the final sender drops, the consumer observes
  `ChannelError.Closed` and returns the accumulated total as `.Ok`.
- `PipelineError` is a typed enum with a `Cancelled` variant and a `Channel` variant for any
  transport failure.

Write `foundation.package` with the Strict profile, run `foundationc package resolve .` once to
write `foundation.lock`, put the source in `src/` and the tests in `tests/`. Add tests named after
the behavior: the full range, `count` of zero, and a cancelled consumer that returns the error
instead of panicking.

Run `foundationc package check`, `foundationc lint`, and `foundationc test` and fix every finding
before reporting.
