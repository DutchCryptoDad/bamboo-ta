# Audit inventory

IDs follow the original audit. Each row has an observable completion condition.
An open row may already have a compatible plotting mode or partial test coverage.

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
| 4.11 | RSI accessor drift | Open | Check direct, accessor, helper and pipeline parameter propagation. Exclude ineffective options from optimization. |
| 4.12 | Examples and signatures | Open | Run package-level, README, generated and script examples against current signatures and stubs. Decide alias compatibility. |
| 4.13 | Accessor writes | Open | Test protected inputs, duplicate names, repeated calls, prefix/suffix and explicit overwrite behavior against pipeline safeguards. |
| 5.1 | Pipeline dependencies | Open | Match sequential and parallel dependent results, diagnose cycles, missing columns, timeouts and collisions. |
| 5.2 | Repeated pipeline indicators | Open | Retrieve each invocation separately with stable IDs or aliases, including repeated runs and ambiguous names. |
| 5.3 | Pipeline copies | Open | Benchmark copying, serialization and peak memory before selecting a parallel transport or caching strategy. |
