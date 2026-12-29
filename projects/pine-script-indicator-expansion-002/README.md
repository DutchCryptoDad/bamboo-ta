# Bamboo TA — Pine Script Indicator Expansion 002

The 25 functions below accept aligned Series and return a DataFrame. Use
closed candles ordered from oldest to newest. Preserve warm-up values when
testing strategies. See the [function reference](../../documentation/indicators.md)
for formulas, first usable candles, settings and individual examples.

```python
import bamboo_ta as bta

# bars has open, high, low, close and volume columns.
gaps = bta.gap_size(bars.open, bars.close, lookahead=False)
events = bars.bta.swing_failure_pattern(lookback=25, ignore=3, lookahead=False)
pipeline = bta.IndicatorPipeline(lookahead=False)
pipeline.add("gap_size", prefix="default").add("gap_size", threshold=0.5, prefix="small")
result = pipeline.run(bars.copy(), show_progress=False)
```

## Inventory

The last column reports median milliseconds per default accessor call in
five batches of five calls on 5,000 rows of repeated BTC data. These local
measurements describe performance only. Validation uses unrepeated data.

| Archive | Category | Public function | Columns | ms |
| ---: | --- | --- | --- | ---: |
| 2764 | trend | `swing_failure_pattern` | sfp_bull, sfp_bear | 0.9 |
| 1379 | trend | `turtle_soup_extremes` | turtle_high, turtle_low | 0.78 |
| 123878 | trend | `filtered_false_breakout` | fbo_bull, fbo_bear | 0.94 |
| 86020 | trend | `swing_percentile_lines` | swing_high, swing_low, swing_25, swing_50, swing_75 | 1.09 |
| 1254 | trend | `rolling_pivot_support_resistance` | pivot_support, pivot_resistance, support_cross, resistance_cross | 1.1 |
| 125519 | trend | `monster_breakout_index` | monster_direction | 0.59 |
| 124433 | momentum | `varadi_oscillator` | dvo | 0.98 |
| 50596 | momentum | `average_sentiment_oscillator` | aso_bulls, aso_bears | 1.07 |
| 18598 | momentum | `larry_williams_proxy_index` | lwpi | 2.02 |
| 35057 | momentum | `composite_index` | composite, composite_fast, composite_slow, composite_up, composite_down | 1.57 |
| 104792 | momentum | `dahl_oscillator` | dahl | 1.65 |
| 5844 | momentum | `extreme_duration` | duration_buy, duration_sell | 1.74 |
| 111615 | momentum | `price_change_sentiment_index` | price_sentiment | 0.72 |
| 4873 | volume | `per_volume_price_impact` | price_impact | 0.47 |
| 96713 | volume | `volume_range_imbalance` | imbalance_bull, imbalance_bear, hidden_activity | 1.31 |
| 125974 | volume | `volume_spread_signals` | vsa_up, vsa_down, vsa_mid_up, vsa_mid_down | 1.63 |
| 63717 | volume | `up_down_volume_ratio` | up_down_volume_ratio | 0.62 |
| 3981 | momentum | `wick_pressure_score` | wick_score, wick_signal | 2.29 |
| 127716 | volatility | `dirty_market_index` | dirty_index | 0.64 |
| 108852 | trend | `katsanos_congestion_index` | congestion | 1.82 |
| 105311 | volatility | `historical_volatility_differential` | hv_differential | 2.49 |
| 4045 | volatility | `volatility_trigger_index` | volatility_trigger | 0.62 |
| 5335 | volatility | `gap_size` | gap_value, gap_trigger, gap_up, gap_down | 0.69 |
| 15440 | trend | `alpha_sutte` | sutte_estimate, sutte_low, sutte_high, sutte_combo | 1.03 |
| 122352 | trend | `time_series_lag_reduction_filter` | lag_filtered, lag_ema | 1.83 |

## Review A–O

| Phase | Result |
| --- | --- |
| A · Selection | [All 25 revisions](sources.json) identify the original author, URL, Pine version, archive ID and source SHA-256. This includes 13 candidates from the previous queue. |
| B · Reuse | Selected studies have MPL-2.0 metadata and headers. Implementations use the analytical rules. Original scripts and raw database records stay outside the package. |
| C · Coverage | [Archive comparison](../pine-script-indicator-expansion/OVERLAP.md) distinguishes pinned ports from related functions and compositions. |
| D · Scope | Map calculations and closed-bar signals. Exclude drawing styles and inactive settings. Preserve source-specific range definitions in the [ATR inventory](../../documentation/atr_variants.md). |
| E · Conversion | Local compiler drafts are candidates only. Do not ship or use their own results as independent evidence. |
| F · Review | Check formulas, denominators, seeds, first complete windows and confirmation timing. |
| G · Implementation | Share private rolling statistics, bound window batches and preserve the original input index. |
| H · V1 | Check prefix stability, changed future bars, invalid parameters, misalignment, repeated timestamps, nullable values, short and constant inputs and repeated pipeline calls. |
| I · V2 | Compare against the [scalar reference](../../tools/expansion_002_reference.py) on dense OHLCV data. |
| J · V3 | Run a separate [PyneCore study](../automated-pine-script-validation/pyne_expansion_002.py) with input and precision controls. This is a manual study, not execution on TradingView. |
| K · Parameters | Exercise defaults and the alternate settings in the source map separately. Signal columns must match exactly. |
| L · Performance | See the table above. Confirm unchanged hashes after optimizing weighted windows. |
| M · Integration | Register category and package exports, browser help, types, accessor and pipeline bindings. |
| N · Regression | Review one addition at a time across three interfaces. Preserve all 739 earlier output hashes and check all 814 after adding 75. Absolute tolerance stays at 1e-9 with zero relative tolerance. |
| O · Handoff | Run the suite, examples, browser and wheel checks. Keep incomplete evidence visible before release. |

### Timing and settings

- Swing percentile levels begin on pivot confirmation. The rightmost tied
  extreme wins. Never backdate a signal to the pivot bar.
- Breakout windows need sufficient history. Missing denominators produce
  unavailable ratios. Rank uses the previous window length as denominator
  even during initial smoothing. EMA starts from the mean of the first full set of valid observations.
  Hull weighting uses integer half and square-root windows.
- Some source constants are exposed for research, including the Turtle
  quiet interval and Composite Index smoothing lengths. The unused long
  input on the original Composite Index does not add a search dimension.
- Gap Size divides by the current open in percent mode. Its threshold is
  inclusive. Alpha-Sutte separates its lagged estimate from the combined
  line. Use each value at the timestamp returned.

## Repeat the checks

Use the repository development environment and the local PyneCore environment
described in the [offline validation guide](../automated-pine-script-validation/README.md).
Set ARCHIVE to the original SQLite file. The validator reads the pinned
sources and creates an ignored review directory. Keep that directory local.

```bash
python tools/validate_expansion_002.py --archive "$ARCHIVE"
python -m pytest -q tests/test_expansion_002.py
python tools/indicator_baselines.py compare
python tools/generate_type_stubs.py --check
python -m pytest -q
```

The [validation levels](../../documentation/validation_levels.md) apply per
parameter set. Review each dataset's levels.json as well as the combined
result. A difference blocks the configuration. The command returns 2 for
a failed comparison, 1 for incomplete individual coverage and 0 for full
coverage on both datasets.

### Recorded local outcome

| Input | Configurations at V3 | Finite comparisons per reference | Largest absolute difference across references |
| --- | ---: | ---: | ---: |
| 800 synthetic candles, seed 202612 | 50/50 | 84,710 | 1.05e-10 or less |
| 1,500 BTC daily candles, 2022-07-05 to 2026-08-12 UTC | 49/50 | 160,361 | 4.15e-10 or less |

All 50 configurations reach V3 when combining evidence for the same
parameters. No comparison needed the four-decimal exception. Default Gap
Size has no 1% trigger on these BTC candles. Its three event columns stay
constant, so that individual case is OPEN (exit 1). The synthetic series
covers both directions. No market bars or thresholds were changed to
create an event. Review the four manifests together with the command below,
using the directory printed on the first line of the validation run.

```bash
python tools/validation_levels.py "$run"/{wave,btc}/gap_size/{formula,engine}/manifest.json --require V3
```

The [combined native review](../automated-tradingview-v4-validation/README.md#supplemental-dogebtc-daily-review)
confirmed all 50 configurations at V4. BTCUSDT covered 49 and DOGEBTC
confirmed both directions for default Gap Size. Validate other settings
separately and replay the intended strategy with exact events and positions
for V5.
