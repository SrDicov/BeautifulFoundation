# Porting notes

## API mapping

| Python | Foundation |
|---|---|
| `slugify(text)` | `Slugify(value)` |

## Test mapping

| Python test | Foundation test |
|---|---|
| `test_punctuation_becomes_single_dash` | `punctuation becomes a single dash` |
| `test_runs_and_outer_whitespace_collapse_away` | `runs and outer whitespace collapse away` |
| `test_empty_and_separator_only_input_is_empty` | `empty and separator-only input is empty` |
| `test_digits_and_mixed_case_are_lowered` | `digits and mixed case are preserved and lowered` |
| `test_trailing_separators_are_trimmed` | `trailing separators are trimmed` |
| `test_underscore_is_a_separator` | `underscore is a separator` |

## Deliberate differences

- The Foundation port classifies ASCII only. Python `str.isalnum()` is Unicode-aware, so a
  non-ASCII letter such as `é` is a separator here rather than part of the slug.
