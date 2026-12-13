# Contributing

Thanks for helping make BeautifulFoundation better. Issues and pull requests are welcome. A few
conventions keep the skills consistent and trustworthy.

## The one rule: every rule needs a source

The skills synthesize Foundation's own material; they are not a list of opinions. Each rule you add
or change must trace to one of these, or to a source of similar weight:

- the [Language 1 specification](https://github.com/mirkobrombin/foundation-lang/blob/main/docs/language.md),
- the [Foundation Code Standard](https://github.com/mirkobrombin/foundation-lang/blob/main/docs/foundation-code-standard.md),
- the [linter](https://github.com/mirkobrombin/foundation-lang/blob/main/docs/linter.md), [formatter](https://github.com/mirkobrombin/foundation-lang/blob/main/docs/formatter.md), or compiler behavior,
- the standard library source under `std/`.

Link the source in your pull request. If two sources disagree, say which one you followed and why.

## Good first contributions

- **A rule the skills get wrong or miss.** Open a "Propose a rule" issue with the source, a short
  example of code an agent writes today, and what it should write instead.
- **A review false positive.** If `foundation-review` flags something that is fine, open a "Review
  false positive" issue with the code and the finding. These become new eval cases.
- **A new eval case.** A realistic prompt, the input files it needs, one assertion per file, and a
  reference solution under `tests/reference/` that the regression suite runs.
- **A broken install path.** Agents move skill directories. If an install step stops working, say
  which agent and which directory layout it expects.

## Change rules

- **A language or FCS rule change lands in the skill and the fixture.** Update
  `skills/foundation-best-practices/references/` and the matching FCS code in `lints/check`.
- **Every Foundation block in the skills and docs must compile and pass Strict lint.**
  `scripts/check-examples.py --lint` compiles each block and lints it with
  `foundationc lint --profile strict`. No block needs a prelude or a skip: every fragment is a
  complete example, or fenced as `text` when its names are placeholders.
- **Every recommended FCS rule must fire in the fixture.** `scripts/check-lints.sh` fails when a
  rule in `lints/fcs.package` has no `// expect: FCSxxxx` marker, when a marker does not fire, when
  the fixture reports an unexpected finding, or when the profile does not promote the rule to an
  error.
- **Eval cases are data, not prose.** `case.yaml`, `prompt.md` frontmatter, and contiguous
  `graders/NN-slug.md` files are validated by `scripts/check-skill.py`.
- **Do not invent public metadata.** A repository, homepage, author, or icon must be real.

## Before a pull request

From `BeautifulFoundation/`:

```sh
python3 scripts/check-skill.py .
python3 scripts/check-examples.py .
bash scripts/check-lints.sh
python3 -m unittest discover -s tests -v
```

Set `FOUNDATIONC` when `foundationc` is not on `PATH`. Fix every failure before submitting.
