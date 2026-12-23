# Property-Based Indicator Contract Testing

`tests/test_property_contracts.py` complements the exact calculation corpus.
It uses Hypothesis to generate valid OHLCV variants and executes every public
registry indicator. For accessor- and pipeline-compatible indicators, their
results must exactly match the direct call.

The generated tests protect result types, names, columns, indexes, input
immutability, and unknown-parameter rejection. Focused properties additionally
cover constant prices, NaN gaps, zero volume, timezone-aware indexes,
mismatched multi-Series indexes, finite/negative/infinite numeric Series,
short histories, and invalid lookbacks. Reviewed domain assumptions and the
representative family inventory live in `tests/property_metadata.py`.

Run the bounded profile used on every CI push:

```bash
BAMBOO_TA_HYPOTHESIS_PROFILE=ci python -m pytest -q tests/test_property_contracts.py
```

Run the broader deterministic profile manually:

```bash
BAMBOO_TA_HYPOTHESIS_PROFILE=full python -m pytest -q tests/test_property_contracts.py
```

Hypothesis reports the indicator name, parameters, generated market-case
values, and minimized failing example. Property tests never regenerate exact
expected values. `tools/indicator_baselines.py compare` remains authoritative for
numerical parity, warm-up NaNs, names, columns, and intentional ATR identities.

Not every mathematical property is universal. Negative volume is invalid
market data; negative prices, infinity behavior, and insufficient warm-up
histories have indicator-specific domains. Add a documented representative
property or reviewed exclusion instead of asserting a convenient but false rule
across all indicators.
