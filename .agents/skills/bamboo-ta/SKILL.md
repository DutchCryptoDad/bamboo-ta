---
name: bamboo-ta
description: Develop, port, optimize and validate Bamboo TA indicators, review calculation baselines, or prepare authorized Bamboo TA GitHub and PyPI releases. Use for this repository and its public Python API. Excludes general trading strategy research.
---

# Bamboo TA

Work from the repository root. Read `AGENTS.md` and the nearest applicable
instructions. Treat review, edits, commits, pushes and publication as distinct
actions. Stay within the requested scope.

## Indicator work

1. Read `documentation/indicator_development.md` and the relevant category.
   Record the source version, formula, smoothing and seed, input order,
   minimum history, outputs, timing and independent expected data. For a Pine
   port, trace each series through the confirmation candle. Record omissions
   and limitations. Do not claim parity from a visual resemblance.
2. Run the pre-edit hash capture in `AGENTS.md`. Keep the same interpreter,
   dependency versions and data for the comparison. For an addition or
   correction also generate a temporary pre-edit review corpus as described
   in `documentation/indicator_baselines.md`.
3. For a new function copy [module](assets/indicator.py.tmpl) and
   [tests](assets/test_indicator.py.tmpl) into the chosen category and tests
   directory. They are a working example, excluded from discovery. Replace
   `example_midrange`, `MIDRANGE`, the calculation, source, options, expected
   values and examples. Keep only applicable inputs. Never ship this example
   as a new indicator. For multiple outputs follow the frame contract in the
   development guide. For an existing function preserve its signature.
4. Register the category import and `__all__`. Verify the package, category,
   module, accessor and pipeline. The adapter supplies the public keyword-only
   policy. Review `bamboo_ta/_options.py` for reductions, retrospective outputs
   and aliases. Check `tests/property_metadata.py` for relevant properties.
5. Test the reference values and first valid row, then the contract matrix
   in `AGENTS.md`. Run the docstring and example validators, regenerate
   documentation and stubs, and inspect the diffs. Exercise the installed
   command examples from `documentation/Development-Tools.md`.
6. Compare after each indicator. Preserve every unaffected hash. For a
   correction or addition use the exact candidate diff and independent
   evidence workflow in `documentation/indicator_baselines.md`. Test the
   candidate in an isolated copy before promotion. Preserve frozen historical
   fixtures. Run the full suite and the authoritative comparison afterward.
7. For optimization, benchmark identical inputs, parameters, modes and
   hardware after establishing correctness. Report before and after timings,
   changed hashes, validation scope and any limits to reference parity.

## Delivery

For Git operations follow the identity and privacy section of `AGENTS.md`
before committing and before every push, including tags. A request to edit
documentation does not authorize publication. For a release use `RELEASE.md`
and check the version against the registry. Keep the same wheel and source
archive through both publication stages. Verify each registry separately.

## Independent indicator validation

Use the [validation framework](../../../projects/indicator-validation-framework/README.md) before accepting reference changes.
Record independent expected values, input identity, source settings, precision,
excluded history, first valid row, exact event alignment and closed-bar tests.
Use an absolute tolerance of 1e-9 and zero relative tolerance. Keep raw exports
and generated reports local. Treat insufficient precision, missing references
and unconfirmed timing as open findings. Report visual review separately.
The analytical release pilot cannot certify TradingView parity.
