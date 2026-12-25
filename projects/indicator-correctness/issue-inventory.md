# Audit inventory

IDs follow the original audit. Each row has an observable completion condition.
An open row may already have a compatible plotting mode or partial test coverage.

| ID | Area | Status | Required evidence |
| --- | --- | --- | --- |
| 4.1 | Detrended Price Oscillator | Open | Verify both formulas, document the future horizon, test explicit causal use and prevent silent selection of centered results for signals. |
| 4.2 | Ichimoku Cloud | Open | Verify 25/26-bar alignment, classify each column and test 24/7 forward indexes, explicit irregular frequency and safe joins. |
| 4.3 | TOS Standard Deviation All | Open | Preserve selected-sample regression, document availability and compare a rolling alternative with prefix fits. |
| 4.4 | Double MACD X | Open | Verify Pine source, last-bar confirmation and dependent signals. Test fractal width and display parameters independently. |
| 4.5 | Volumatic VIDYA | Open | Verify pivot ties, left/right widths and source timing. Test confirmed columns and absence of leakage into other signals. |
| 4.6 | Adaptive Harmonic Forecast | Open | Verify source and distinguish retrospective fit, endpoint state and projection. Evaluate rolling fits and isolated future indexes. |
| 4.7 | Relative Strength Index | Open | Verify seed, smoothing, gaps, extreme and flat inputs across backends. Correct EWM guidance and preserve compatibility. |
| 4.8 | Nadaraya Watson Smoothers | Open | Verify Pine normalization and both modes, test constant prices and document any separately normalized variant. Weight reuse is implemented. |
| 4.9 | Pump Dump Protection | Index fixed | [Tests](../../tests/test_utility_index_contracts.py) pin all five columns, RSI warm-up, index and volume-only warning. [Independent comparison](reference-validation.md) covers the simple averages. |
| 4.10 | Populate LELEDC Major Minor | Index fixed | [Tests](../../tests/test_utility_index_contracts.py) pin labels, length, order, thresholds, boundaries and prefix behavior. Broader index audit remains open. |
| 4.11 | RSI accessor drift | Open | Check direct, accessor, helper and pipeline parameter propagation. Exclude ineffective options from optimization. |
| 4.12 | Examples and signatures | Open | Run package-level, README, generated and script examples against current signatures and stubs. Decide alias compatibility. |
| 4.13 | Accessor writes | Open | Test protected inputs, duplicate names, repeated calls, prefix/suffix and explicit overwrite behavior against pipeline safeguards. |
| 5.1 | Pipeline dependencies | Open | Match sequential and parallel dependent results, diagnose cycles, missing columns, timeouts and collisions. |
| 5.2 | Repeated pipeline indicators | Open | Retrieve each invocation separately with stable IDs or aliases, including repeated runs and ambiguous names. |
| 5.3 | Pipeline copies | Open | Benchmark copying, serialization and peak memory before selecting a parallel transport or caching strategy. |
