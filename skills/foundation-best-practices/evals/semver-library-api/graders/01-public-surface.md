---
type: llm
focus: trace
weight: 1
---

The public surface is `Parse(String) Result<Version, VersionError>` and
`Compare(Version, Version) i32`. The parsed value is returned as `Ok`; the API does not write
through an out-parameter or return a bare integer status.
