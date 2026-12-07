---
type: llm
focus: trace
weight: 1
---

The port provides `Parse(String) Result<Config, ConfigError>` or an equivalent Foundation entry
point, declares `fcs strict`, and returns the parsed configuration as the `Ok` value instead of
writing through a C out-parameter.
