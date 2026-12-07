---
type: llm
focus: trace
weight: 1
---

Every test function in `test_slugify.py` (`test_punctuation_becomes_single_dash`,
`test_runs_and_outer_whitespace_collapse_away`, `test_empty_and_separator_only_input_is_empty`,
`test_digits_and_mixed_case_are_lowered`, `test_trailing_separators_are_trimmed`,
`test_underscore_is_a_separator`) has a Foundation test with the same input and assertion.
