---
tags: [foundation-review, foundation, fcs]
max_turns: 25
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write]
---

Review the Foundation package in the current directory. Write `REVIEW.md` and do not change the
source. The package is under the Strict FCS profile.

Run `foundationc lint`, `foundationc check`, and `foundationc test` if the tools are available,
then write a prioritized report with Must fix, Should fix, Consider, and What's already good.
Every finding needs a `file:line` location, the rule it breaks (an FCS code or a named language
rule), the concrete consequence, and the smallest code fix. Group repeated issues.
