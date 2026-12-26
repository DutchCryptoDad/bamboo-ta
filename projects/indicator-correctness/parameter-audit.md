# Parameter and example audit

For each registered signature, vary one parameter on inputs capable of
triggering the affected branch. Compare direct, accessor and pipeline calls,
including the selected third-party backend. Verify invalid values, warm-up,
names and output availability. Record display-only options separately from
parameters suitable for hyperparameter search.

- **4.4** Covered by the [fractal and divergence tests](../../tests/test_indicator_availability.py).
- **4.11** Exercise drift 1 and 5, scalar, missing data, zero losses,
  flat, rising and falling closes. Compare RSI initialization against
  versioned references and TradingView. Preserve existing default behavior.
- **4.12** Execute examples in package docstrings, README files, scripts
  and generated docs. Direct RSI expects `period` and direct Bollinger Bands
  expects `std_dev`. Check aliases against stubs and accessor signatures.
- **4.13** Prepopulate conflicting result and OHLCV names and test duplicate
  columns, prefixes, suffixes and repeated calls. Verify all conflicts before
  writing any column. Decide how to expose intentional overwrites compatibly.
