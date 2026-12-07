---
type: llm
focus: trace
weight: 1
---

The port stays focused on slugification: the public surface is the slug function plus the
helpers the type needs, with no unrelated features. It may be longer than the Python original
because types and call-site ownership are explicit, but it does not reimplement Unicode or the
standard string operations.
