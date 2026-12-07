---
type: llm
focus: trace
weight: 1
---

`PORTING.md` maps the C functions and tests to the Foundation code, explains the switch from a
status code plus out-parameter to `Result<Config, ConfigError>`, and records at least one
deliberate difference such as the error payloads or the `bool verbose` field. The final report
shows `foundationc package check`, `foundationc lint`, and `foundationc test` passing, or states
exactly which finding remains and why.
