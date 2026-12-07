---
type: llm
focus: trace
weight: 1
---

Ordinary and malformed text never panics: empty input, separator-only input, and arbitrary
punctuation all return a String. The only permitted panic is an unreachable internal invariant,
and `Slugify` itself is total over every String.
