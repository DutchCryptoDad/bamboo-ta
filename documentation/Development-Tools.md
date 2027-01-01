# Bamboo TA development tools

Run all commands from the repository root. On macOS or Linux, set up a development environment once with Python 3.10 or later.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
```

In a new terminal, run `source .venv/bin/activate` again.

## Explore installed indicators

Run `bta-start-here` or `start-here` from any directory after installation.
Use `python -m bamboo_ta.start_here --search rsi` to check the active
interpreter. The [browser guide](browser.md) covers parameter editing,
comparisons and code generation. Use the test tools below for verification.

## 1. Test one indicator

```bash
python tools/test_indicator.py relative_strength_index 1d
```

Run RSI on the bundled daily candles. Review the output shape, missing values and latest results. Replace `relative_strength_index` with another public indicator name to test it.

## 2. Test all indicators

```bash
python tools/test_all_indicators.py
```

Run all registered indicators on daily candles by default. Check the summary for failures and skipped items. Use the baseline check below to verify numerical results.

## 3. Compare calculations with reviewed baselines

```bash
python tools/indicator_baselines.py compare
```

Run this before and after changing calculations. It checks values, missing data, indexes and output names without rewriting the references. Investigate any difference before updating a baseline.

For optimization work, use [before and after hashes](indicator_baselines.md#check-exact-output-hashes-during-optimization) to detect even changes below the numeric tolerance.

## 4. Refresh the indicator documentation

```bash
python tools/fetchdocstrings.py
```

Run after adding an indicator or editing docstrings. This **rewrites** `documentation/indicators.md` and updates the indicator list in `README.md`. Review both files with `git diff -- README.md documentation/indicators.md`.

## 5. Check type hints and autocomplete

```bash
python tools/generate_type_stubs.py --check
```

Check whether the generated type stubs match the public API without changing files. After an intentional API change, run `python tools/generate_type_stubs.py` without `--check`, review the changes and repeat the check.

## 6. Verify a release locally

```bash
./release-check.sh
```

Run before publishing. The script runs the test suite, baseline and documentation checks, an HTML export, a quick benchmark and typing checks. It then builds, inspects and tests the wheel in a separate environment.

The script stops at the first failure. Fix the reported problem and rerun it. **Nothing is published to PyPI.**
