from slugify import slugify


def test_punctuation_becomes_single_dash():
    assert slugify("Hello, World!") == "hello-world"


def test_runs_and_outer_whitespace_collapse_away():
    assert slugify("  multiple   spaces  ") == "multiple-spaces"


def test_empty_and_separator_only_input_is_empty():
    assert slugify("") == ""
    assert slugify("---") == ""


def test_digits_and_mixed_case_are_lowered():
    assert slugify("CamelCase123") == "camelcase123"


def test_trailing_separators_are_trimmed():
    assert slugify("trailing---") == "trailing"


def test_underscore_is_a_separator():
    assert slugify("a_b") == "a-b"


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
    print("all slugify tests passed")
