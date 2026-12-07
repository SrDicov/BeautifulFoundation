---
type: llm
focus: trace
weight: 1
---

Lines that do not match ERROR, WARN, INFO, or DEBUG are skipped and counted in the skipped total;
they do not abort the run and are not treated as one of the levels. A bare level token with no
message is accepted as that level.
