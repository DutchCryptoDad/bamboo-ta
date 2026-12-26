# Parameter and example audit

For each registered signature, vary one parameter on inputs capable of
triggering the affected branch. Compare direct, accessor and pipeline calls,
including the selected third-party backend. Verify invalid values, warm-up,
names and output availability. Record display-only options separately from
parameters suitable for hyperparameter search.

- **4.4** Covered by the [fractal and divergence tests](../../tests/test_indicator_availability.py).
- **4.11** RSI now computes differences at the chosen positive integer lag.
  The independent test uses explicit exponential weights for lags 1 and 5.
  Default hashes are unchanged. Only the RSI signature and default parameter
  record were updated in the reviewed manifest.
- **4.12** RSI accepts either period or length on all three routes.
  Bollinger Bands uses std_dev and accepts std on the accessor alone. Equal values are
  accepted and conflicting values raise. Tests execute the package introduction, README tutorial
  and accessor examples. Generated examples and stubs have separate checks.
- **4.13** Append checks the complete result before writing. Duplicate column
  names and differing indexes are rejected. Existing OHLCV columns cannot
  be replaced. Use overwrite=True for intentional replacement of other
  columns or choose a supported output prefix to keep both calculations.

Run [the regression tests](../../tests/test_api_contracts.py) with
`python -m pytest -q tests/test_api_contracts.py`.
