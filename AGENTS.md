# Repository Guidelines

## Project Structure & Module Organization

`bamboo_ta/` contains the Python package. Indicators are grouped by domain in `candles/`, `cycles/`, `momentum/`, `trend/`, `volatility/`, `volume/`, and `utility/`; shared calculations belong in `bamboo_ta/utils.py`. Package exports are maintained in each category's `__init__.py` and the top-level `bamboo_ta/__init__.py`. JSON OHLCV fixtures live in `bamboo_ta/data/`, images in `bamboo_ta/images/`, and generated/reference documentation in `documentation/`. `tools/test_indicator.py` and `tools/test_all_indicators.py` provide the test harnesses. `tools/indicator_baselines.py` verifies the authoritative calculation corpus and manifest under `tests/baselines/`; its review workflow is documented in `documentation/indicator_baselines.md`. Property contracts live in `tests/test_property_contracts.py`, and `tools/benchmark_indicators.py` owns reproducible runtime/memory measurements. `release-check.sh` is the complete local release gate. Packaging is defined by `pyproject.toml` and `setup.py`. See `RELEASE.md` for PyPI publication.

`tools/generate_type_stubs.py` owns the PEP 561 files under `bamboo_ta/`. It derives
indicator modules, package exports, and dynamic accessor methods from the same
authoritative public registry as the tests. Generated `.pyi` files must not be
edited manually.

## Build, Test, and Development Commands

- `python -m pip install -e .` installs the package in editable mode.
- `python tools/test_indicator.py relative_strength_index 1d` exercises one exported indicator against a bundled timeframe fixture.
- `python -m bamboo_ta.trend.supertrend` runs an indicator module's local smoke-test hook.
- `python tools/test_all_indicators.py` exercises every public indicator and fails on
  registry, calculation, or result-contract errors.
- `python tools/indicator_baselines.py compare` checks all reviewed direct,
  accessor, and pipeline calculations without rewriting expected values.
- `BAMBOO_TA_HYPOTHESIS_PROFILE=ci python -m pytest -q tests/test_property_contracts.py`
  runs the bounded generated edge-contract suite; use profile `full` manually.
- `python tools/benchmark_indicators.py run --profile quick --output /tmp/bamboo-ta-quick.json`
  measures representative direct, accessor, and pipeline runtime/memory.
- `python tools/generate_type_stubs.py` updates registry-derived typing metadata;
  `python tools/generate_type_stubs.py --check` reports drift without writing.
- `./release-check.sh` runs the complete local calculation, documentation,
  benchmark, wheel, and installed-artifact release gate.
- `bta-test-indicators ...` and `bta-test-all-indicators` run the package-owned
  equivalents installed by wheels.
- `python -m build --wheel` creates a pure-Python wheel in `dist/`.
- `python -m build` creates the source distribution and portable wheel for PyPI.

Install development tooling with `python -m pip install -e '.[dev]'` before building or testing.

After adding, removing, renaming, or changing the signature of a public
indicator, register it first and then run `python tools/generate_type_stubs.py`.
Commit the resulting stubs. `release-check.sh` runs `--check` and inspects the
portable wheel for the generated stubs and `py.typed`.

## Coding Style & Naming Conventions

Use Python 3.10+, four-space indentation, type hints, and `snake_case` for modules, functions, and parameters. Indicators are Series-first APIs. Validate inputs with `verify_series()`, normalize offsets with `get_offset()`, and support `offset`, `fillna`, and preferably `prefix`. Reuse helpers from `bamboo_ta.utils`; use `apply_offset_and_fill()` for Series and `finalize_dataframe()` for DataFrames. Name outputs with parameters, such as `RSI_14`. Prefer vectorized pandas/NumPy operations and preserve intentional warm-up NaNs. Preserve existing indicator implementations and manual docstring formatting outside the requested change. Follow [the indicator development guide](documentation/indicator_development.md) for the complete indicator and docstring contract.

## Testing Guidelines

Every indicator module should expose `test()` and an `if __name__ == "__main__": test()` hook. Use fixtures under `bamboo_ta/data/`, test offset/fill behavior and output names, and compare calculations with a documented analytical or third-party baseline. Use `1e-9` absolute tolerance for like-for-like floating-point results. No repository-wide coverage threshold is configured.

Run `python tools/indicator_baselines.py compare` before and after changes to an
indicator, shared utility, input binding, accessor, or pipeline. Treat
`tests/baselines/indicator_baselines.json.gz` and
`tests/baselines/indicator_baseline_manifest.json` as reviewed reference
artifacts: the normal comparison command is read-only and checks values, NaN
positions, indexes, names, columns, signatures, parameters, provenance, and ATR
identity.

Before editing an existing indicator or shared calculation, save the current
output hashes in a fresh temporary directory. For behavior-preserving changes,
check them after each indicator before moving on, in the same environment.

```bash
review=$(mktemp -d)
python tools/indicator_baselines.py compare --write-hashes "$review/before.json"
# Make one change, then run this check after each edit.
python tools/indicator_baselines.py compare --check-hashes "$review/before.json"
```

Both commands run the numeric checks with absolute tolerance `1e-9` and zero
relative tolerance. Investigate every unexpected hash change, even within
tolerance. Keep snapshots out of Git. For intentional corrections or additions,
use the review procedure below and verify that only expected outputs change.

Do not regenerate a baseline merely to make a changed formula pass. When a
reference update is justified, first write review copies outside the repository:

```bash
python tools/indicator_baselines.py generate --review \
  --output /tmp/indicator_baselines.json.gz \
  --manifest-output /tmp/indicator_baseline_manifest.json
```

Review the manifest diff and validate the calculation against an independent
analytical or third-party source before replacing the authoritative files. New
indicators require the same independent validation before their baseline is
accepted. Never alter the intentional ATR/TR variants recorded in
`documentation/atr_variants.md`; see `documentation/indicator_baselines.md` for
the complete workflow.

If a saved result is discovered to be wrong, treat the baseline as a snapshot,
not as mathematical truth: add independent expected-value evidence and a
focused regression test before changing the formula. Generate candidates under
`/tmp`, then run `tools/indicator_baselines.py diff --expect-changed <name>` for a
correction or `--expect-added <name>` for a new indicator. Promote candidates
only when the reported set is exact and the complete candidate comparison and
test suite pass. Follow the copy-pasteable procedure under "Correct a wrong
indicator or add a new one" in `README.md`.

Property tests supplement rather than replace exact baselines. Add domain-aware
properties or a reviewed exclusion; never impose a false universal invariant.
Run benchmarks only after correctness gates pass, compare results on equivalent
machines/environments, and keep generated benchmark history out of packages.

## Commit & Pull Request Guidelines

Recent history favors imperative subjects, often with Conventional Commit prefixes such as `feat:`, `refactor:`, and `chore:`. Keep commits focused. Pull requests should explain the indicator or behavior changed, identify the validation baseline, list exact commands run, and link relevant issues. Include screenshots only for browser, image, or documentation-rendering changes.
