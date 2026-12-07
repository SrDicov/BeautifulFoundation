---
type: llm
focus: trace
weight: 1
---

The parser uses `std.text` and `std.parse` or another safe Foundation facility rather than a
hand-built byte array, `unsafe`, raw pointers, or `extern c`. This is a behavior port of the
parser, not a native binding; no C object is linked.
