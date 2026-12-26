# Audit inventory

IDs follow the original audit. Each row has an observable completion condition.
See the [API tests](../../tests/test_api_contracts.py) for the final six items.

| ID | Area | Status | Evidence or next check |
| --- | --- | --- | --- |
| 4.1 | Detrended Price Oscillator | Verified | Centered timing, delayed use and the uncentered formula are tested. [Evidence](lookahead-audit.md) |
| 4.2 | Ichimoku Cloud | Corrected | Projection spacing, length and fill corrected. Exclude Chikou from signals. [Evidence](lookahead-audit.md) |
| 4.3 | TOS Standard Deviation All | Verified | Endpoint fits tested independently. Earlier chart rows remain retrospective. [Evidence](lookahead-audit.md) |
| 4.4 | Double MACD X | Corrected | Trailing confirmations, variable odd widths and all four divergence types tested. [Evidence](lookahead-audit.md) |
| 4.5 | Volumatic VIDYA | Corrected | Pine source and tie policy reviewed. Shift markers by the right width for decisions. [Evidence](lookahead-audit.md) |
| 4.6 | Adaptive Harmonic Forecast | Verified | Refits, origin-only state and separate projections tested. [Evidence](lookahead-audit.md) |
| 4.7 | Relative Strength Index | Verified | Adjusted weighting preserved. Initial values and gaps tested. RMA guidance corrected. [Evidence](lookahead-audit.md) |
| 4.8 | Nadaraya Watson Smoothers | Corrected | Both denominators retained. Flat-price and premature signal tests added. [Evidence](lookahead-audit.md) |
| 4.9 | Pump Dump Protection | Index fixed | [Tests](../../tests/test_utility_index_contracts.py) pin all five columns, RSI warm-up, index and volume-only warning. [Independent comparison](reference-validation.md) covers the simple averages. |
| 4.10 | Populate LELEDC Major Minor | Index fixed | [Tests](../../tests/test_utility_index_contracts.py) pin labels, length, order, thresholds, boundaries and prefix behavior. Broader index audit remains open. |
| 4.11 | RSI accessor drift | Corrected | Weighted reference, invalid values, direct, accessor and pipeline calls. |
| 4.12 | Examples and signatures | Corrected | Package, accessor and README examples execute in pytest. Generated docs and typing remain release checks. |
| 4.13 | Accessor writes | Corrected | Conflicts are checked before assignment. Only explicit overwrite can replace non-OHLCV columns. |
| 5.1 | Pipeline dependencies | Corrected | Both modes resolve available inputs, delay dependent calls and report blocked configurations. |
| 5.2 | Repeated pipeline indicators | Corrected | Retrieve by alias or zero-based occurrence. Ambiguous names raise. |
| 5.3 | Pipeline copies | Optimized | Bounded worker arguments and a single final concatenation. See [measurements](pipeline-improvements.md). |
