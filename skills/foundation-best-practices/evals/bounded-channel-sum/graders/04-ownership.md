---
type: llm
focus: trace
weight: 1
---

Ownership is correct: the channel `sender` and `receiver` are transferred with `$` into the tasks,
each task handle is waited exactly once, and no handle is waited twice or used after its move. A
dropped handle is not used as if it were detached work.
