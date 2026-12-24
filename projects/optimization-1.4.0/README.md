# Bamboo TA 1.4.0 optimization project

Target branch `dev` · Target release 1.4.0 · Library-wide performance review

## Library-wide review of 65 candidates

The [complete measurements](indicator-timings.csv) cover the 63 additional
candidates from the 10 ms screen plus two earlier regression indicators.
The reference is `f14c8a5`. Changes in 63 implementations also accelerate
`projection_oscillator` through `least_squares_moving_average`. The trial
for `linear_regression_candles` showed no reliable gain and was discarded.
Its two measurements show the variation between runs of unchanged code.

Median direct-call times summed across the 65 candidates fell from
5,441.39 ms to 1,633.80 ms (3.33×). The screen and this comparison are
separate runs. These figures exclude the backtest engine and cache behavior.
The default one-bar `exhaustion_candles` window always returns zero counts.
Its shortcut does not apply to longer windows.

### Measurement procedure

- Use the first 5,000 Binance spot BTC/USDT five-minute candles of January
  2024 in chronological order with a RangeIndex. The local run used macOS
  arm64, CPython 3.14.7, NumPy 2.3.3 and pandas 2.3.3.
- For each name in the CSV, use `public_indicators()` and `build_call_plan`
  from `tools.indicator_baselines` with a fresh frame copy. Time three direct
  calls with the plan's arguments and default settings. Take the median
  excluding argument preparation and result serialization.
- Follow the [exact hash procedure](../../documentation/indicator_baselines.md#check-exact-output-hashes-during-optimization)
  for each indicator and repeat on the integrated tree. All 721 hashes
  matched with the original numeric checks intact (absolute tolerance
  `1e-9`, zero relative tolerance). The reviewed corpus was unchanged.
- Compare serialized results with the reference on the 5,000 bars and
  five 400-row variants (float32, gaps and zero values, flat prices,
  descending indexes, duplicate labels). Also check 1,200-row samples
  with alternative parameters, missing data and integer inputs. All
  585 comparisons matched in this environment.
- Run `python -m pytest -q tests/test_optimization_windows.py` for focused
  edge cases and `./release-check.sh` for the integrated release checks.

## Scope

Reduce runtime while preserving every public output, signature, default,
index, column order, dtype, warm-up, offset and fill behavior. Keep the
reviewed calculation corpus unchanged. Use absolute tolerance `1e-9` and
zero relative tolerance for numeric checks. Require exact agreement for
signals, labels and missing-value positions.

| Indicator | Approach | Behavior to protect |
| --- | --- | --- |
| `stochastic_momentum_index_mfi` | Rolling nearest quantiles | Full positional warm-up, partial missing data, all eight columns |
| `td_sequential` | Count from the latest false bar | Cap at 13, retain label comparisons for duplicate or unsorted indexes |
| `ehlers_fisher_stochastic_center_of_gravity` | Accumulate by lag and use rolling extrema | Initial zeros, zero denominators and trigger shift |
| `root_derivation_loop` | Vectorize each lag | Newest-first sums and negative votes for missing history |
| `nadaraya_watson_smoothers` | Reuse Gaussian weights across rows | Both warm-up denominators and reversal signals |
| `vwap_divergence` | Screen candidates before applying cooldowns | Current ATR for all gaps, separate last accepted signal per side |
| `polynomial_regression_clustering` | Assign each window in one distance matrix | First minimum on ties, empty clusters, original least-squares fit |
| `linear_regression_candles` | Reuse the scaled regression matrix | Separate least-squares solve per window, SMA and EMA signals |
| `geometric_mean` | Use raw rolling arrays | Shift only windows containing zero |
| `log_geometric_mean` | Use raw rolling arrays | Single-value result, missing values and log domain |
| `pivot_point_supertrend` | Update ATR and trailing bands in arrays | Per-bar rounding, pivot confirmation and signal timing |

## Reproduce the comparison

Use an editable development installation. For a before/after comparison
run the same benchmark driver against each source tree with identical
Python and dependency versions. The initial reference is commit `01d2c12`.
The profile uses 5,000 deterministic candles, one warm-up with RSS sampling
and three timed direct calls. Compare the median times. Check the recorded
package paths before interpreting results.

```bash
python tools/indicator_baselines.py compare
python -m pytest -q tests/test_optimization_parity.py
python tools/benchmark_indicators.py run --profile optimization --output /tmp/bta-candidate.json
python tools/benchmark_indicators.py compare /tmp/bta-reference.json /tmp/bta-candidate.json
./release-check.sh
```

Create `/tmp/bta-reference.json` with the same run command on the reference
tree first. Copy the benchmark driver there if it predates the profile.
Investigate memory flags in fresh processes. Peak RSS growth depends on
previous allocations. Keep reports outside the package.

## Further work

1. Profile the remaining registered indicators by calculation time and
   actual cache misses in the backtest workload.
2. Keep the earlier benchmark profiles stable for comparisons and record
   the inputs and parameters for additional timings.
3. Handle future Pine Script ports separately. Record the source, inputs,
   TradingView reference output, warm-up and repaint behavior before
   implementation. Establish correctness before measuring speed.

Follow the [development guide](../../documentation/indicator_development.md)
and [baseline review procedure](../../documentation/indicator_baselines.md).
Add new exports to the public registry, regenerate stubs and documentation,
and cover supported direct, accessor and pipeline calls. The release version
is set during [release preparation](../../RELEASE.md).

## First group results

On macOS arm64 with CPython 3.14.7, NumPy 2.3.3 and pandas 2.3.3,
the optimization profile measured the following median times in milliseconds.
These are local measurements for direct calls including result validation.
They do not estimate the runtime of a full backtest.

| Function | Reference | Optimized |
| --- | ---: | ---: |
| `stochastic_momentum_index_mfi` | 1244.265 | 26.387 |
| `td_sequential` | 1047.355 | 0.788 |
| `ehlers_fisher_stochastic_center_of_gravity` | 357.783 | 1.299 |
| `root_derivation_loop` | 328.933 | 27.172 |
| `nadaraya_watson_smoothers` | 1281.357 | 8.489 |
| `vwap_divergence` | 334.926 | 2.611 |
| `polynomial_regression_clustering` | 12566.958 | 666.105 |

The single warm-up RSS comparison flagged Root Derivation Loop (+64 KiB)
and Polynomial Regression Clustering (+400 KiB). With three fresh Python
processes per implementation, median RSS growth went from 496 to 368 KiB
and from 352 to 416 KiB respectively. Both medians were within the 20%
threshold. Check larger inputs separately before drawing conclusions about
memory use on long histories.

All seven outputs matched exactly on the first 5,000 Binance BTC/USDT
five-minute bars of January 2024 and on five additional input variants
per indicator. The latter used alternative parameters with float32,
missing values, flat prices, descending indexes and duplicate labels.
The reference failed on extra nullable Float64 trials for SMI MFI, TD
Sequential, Root Derivation Loop and VWAP Divergence. These trials are
excluded from the 42 exact comparisons.

## Second group results

Use the [exact hash workflow](../../documentation/indicator_baselines.md#check-exact-output-hashes-during-optimization)
before and after each edit. Run `python -m pytest -q tests/test_optimization_group2.py`
and use `--profile optimization-2` in the benchmark procedure above, with
separate report files. The reference for this group is `8232a97`.

Median direct call times in milliseconds on 5,000 deterministic candles
with default parameters, macOS arm64, CPython 3.14.7, NumPy 2.3.3 and
pandas 2.3.3 were as follows.

| Function | Reference | Optimized |
| --- | ---: | ---: |
| `linear_regression_candles` | 528.841 | 137.337 |
| `geometric_mean` | 253.409 | 13.977 |
| `log_geometric_mean` | 402.452 | 18.620 |
| `pivot_point_supertrend` | 362.987 | 27.454 |

All 721 output hashes matched across 267 direct, 227 accessor and 227
pipeline calls. Each optimized indicator also matched the reference
exactly on the first 5,000 Binance BTC/USDT five-minute candles of January
2024 and five 200-row variants with alternative parameters, offset and
prefix. These covered float32, missing and nonpositive values, constant
prices, reversed indexes and duplicate labels.
