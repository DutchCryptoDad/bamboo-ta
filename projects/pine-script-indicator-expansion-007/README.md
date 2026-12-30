# Bamboo TA — Pine Script Indicator Expansion 007

This selection completes the numerical review of groups A and B from
[Expansion 006](../pine-script-indicator-expansion-006/README.md).
The 33 functions return 132 columns including 53 discrete outputs.
The [indicator catalog](../../documentation/indicators.md) contains source
credits, settings, formulas, output labels, warm-up rules and worked examples.

## Usage

Use aligned series from ordered, closed candles. Retain the full lookback
including initialization history. Delays are part of the calculation.

```python
import bamboo_ta as bta

events = bta.liquidity_pools(df["high"], df["low"], depth=4)
pressure = df.bta.volume_pressure_analysis(length=30, prefix="daily")
pipeline = bta.IndicatorPipeline(lookahead=False)
pipeline.add("twin_range_filter").add("adaptive_connors_rsi")
features = pipeline.run(df.copy(), show_progress=False)
```

## Calculation boundaries

The following table defines which numerical study each function exposes.
Read the original chart title as attribution, not an assertion that all
optional settings or graphical objects were reproduced. No order placement,
alert delivery, rendering or external market data is included.

| Group | Archive ID | Function | Scope |
| --- | --- | --- | --- |
| A | 64109 | `twin_range_filter` | Paired ranges and alternating signals. |
| A | 125449 | `volume_adjusted_schaff_trend_cycle` | Volume-weighted stochastic cycle, without chart labels. |
| A | 94404 | `triple_smoothed_signals` | EMA mode and signal crossings. |
| A | 88633 | `jon_andersen_standard_error_bands` | Trailing regression, residual bands and confirmed turns. |
| A | 109723 | `ehlers_price_radio` | Price derivative, AM envelope and FM clipping. |
| A | 64097 | `smart_money_interest_index` | Separate normalization of the buy ratio, unlike the shared peak in Smart Money Volume Index. |
| A | 85411 | `trend_magic_enhanced` | Default unsmoothed CCI stop and direction. |
| A | 117132 | `super_smoother_ma_oscillator` | Filter, histogram and ATR-gated crosses without hue calculations. |
| A | 99118 | `adx_divergence_gap_monitor` | ADX, both directional indices, gap and separation events. |
| A | 132083 | `adaptive_connors_rsi` | Z-score regime, default threshold pairs and persistent decision. |
| A | 136764 | `price_heat_meter` | Normalized price and retained heat after peaks and troughs. |
| A | 110967 | `stochastic_candles` | Default EMA mode, aggregated over up to 28 horizons. |
| A | 100438 | `bias_and_sentiment_strength` | Six default component series with unit scales. |
| A | 89440 | `momentum_trail_oscillator` | Hull-based momentum, weighted trails and level exits. |
| B | 64069 | `liquidity_pools` | Confirmed swing levels and liquidity crossings, independent of line widths. |
| B | 64051 | `fair_value_gap_detector` | Defensive gap mode, latest proximal level and first touch per side. |
| B | 105047 | `equal_high_low` | RSI-filtered pair formation. No subsequent zone management. |
| B | 2871 | `balanced_price_range` | Opposing gap intersections and next-bar alerts with clean-only filtering off. |
| B | 64091 | `rsi_swing_indicator` | Freeze the completed leg at the opposite RSI zone. |
| B | 101165 | `rsi_range_breakouts` | RSI breakout colors expressed as states, range exits and center. No graphical order-block geometry. |
| B | 5594 | `volume_pressure_analysis` | Body and volume ratios and their difference. No dashboard percentages. |
| B | 132043 | `rolling_atr_bands` | Raw closed-bar band breaks and wick retests before visual label cooldown. |
| B | 118156 | `pivot_price_change_rate` | Excursions from tracked pivots on the first knowable bar. |
| B | 64041 | `delta_rsi_oscillator` | Quadratic endpoint derivative, normalized error, signal EMA and zero crosses. No strategy orders. |
| B | 114925 | `obv_divergence` | Regular OBV divergences emitted once at eligible pivot confirmation. |
| B | 82547 | `adx_volatility_waves` | ADX, smoothed volatility edges and width. No zone subdivisions or marker cooldown. |
| B | 103384 | `progressive_trend_tracker` | Default variable average mode and two price boundaries. |
| B | 120645 | `bollinger_ott_spread` | Variable average mode with a two-bar delay for both trackers. |
| B | 87737 | `adaptive_money_flow_index` | Three clusters fitted per bar. Missing directed flow has undefined MFI. Ties are not assigned. |
| B | 5188 | `redk_auto_stepping_ladder` | Daily auto-step Donchian mode and CoRa signal. Other timeframe step rules are excluded. |
| B | 64116 | `williams_fractal_trailing_stops` | Symmetric confirmation depth and closing-price flips. |
| B | 57005 | `divergence_weighted_supertrend` | Opposing pressure divergence adjusts the trail for up to 200 bars. |
| B | 93475 | `tweezers_and_kangaroo_tail` | Tweezer matches and two reversal tails with room checks. |

## Import exclusions

[The exclusion list](excluded.json) contains the other 32 script IDs from
groups C and D. Discovery classifies these as excluded before considering
a name, existing review or port. Direct conversion rejects each ID before
opening the archive. A new revision with the same ID remains excluded.
An archive survey can still count these scripts. Neither the database nor
its source records are changed. This is an ID policy, so a separate upload
with a different ID requires its own review.

## Reproduce validation

Use the local archive and the pinned PineTS runtime described in the
[automated validation guide](../automated-pine-script-validation/README.md).
The optional output path must be a fresh directory outside the checkout.

```bash
python tools/validate_expansion_007.py --archive "$ARCHIVE"
python -m pytest -q tests/test_expansion_007.py tests/test_discover_indicators.py
python tools/indicator_baselines.py compare
```

The V3 comparisons cover 66 configurations on 1,300 synthetic candles.
Each combines a separate numerical reference and an isolated PineTS
calculation study. These studies specify initialization, zero denominators
and confirmation rules explicitly. They do not execute the full chart
scripts or certify native TradingView parity. A separate numerical
regression uses 1,499 historical daily BTC candles and excludes the final
fixture row. Sparse signals need transitions in the synthetic tests.

| Phase | Review or check |
| --- | --- |
| A | Identify the 14 and 19 accepted candidates and the 32 exclusions. |
| B | Verify archive versions and source hashes using [the replay mapping](sources.json). |
| C | Check notices, cite authors and document scope. |
| D | Compare existing functions, especially range filters, Schaff cycles and volume indices. |
| E | Define numerical outputs and candle availability. |
| F | Register the six categories, input bindings and typed calls. |
| G | Check direct, accessor, browser and repeated pipeline use. |
| H | Check missing data, flat series, empty input, index alignment and options. |
| I | Test truncated prefixes, changed future bars and event timing. |
| J | Compare [independent mathematical formulas](../../tools/expansion_007_reference.py) at two settings. |
| K | Run [independent PineTS calculations](../../tools/validate_expansion_007.py) with matching settings. |
| L | Keep the prior 456 records and 1,288 output hashes. Review the ATR inventory identity separately. |
| M | Run examples, smoke tests, both test suites and selective build checks. |
| N | Update discovery policy, the catalog, typing, the changelog and release selection. |
| O | State the validation level and limitations. Preserve only reusable evidence and tools. |

Follow [the validation levels](../../documentation/validation_levels.md).
The four-decimal exception applies only to initial continuous comparisons.
Flags, states, transitions, timestamps and missing positions must agree
exactly. Existing baseline outputs retain absolute tolerance 1e-9, zero
relative tolerance and exact SHA-256 checks.
