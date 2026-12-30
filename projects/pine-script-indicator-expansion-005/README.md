# Bamboo TA — Pine Script Indicator Expansion 005

The [previous parameter review](../pine-script-indicator-expansion-004/README.md#follow-up-decisions-for-52-candidates)
identified 52 scripts. Average Difference already matched price-mode momentum
acceleration, leaving 51 candidates. This project adds 40 functions and 182
columns including 57 discrete signals. The public registry reaches 421 functions.
No trading performance assessment is implied.

## Usage

Use complete aligned candles in chronological order. Each function returns a
DataFrame. Keep enough history for the selected windows. The
[function catalog](../../documentation/indicators.md) includes source credits,
examples, default parameters, output labels and warm-up details.

```python
import bamboo_ta as bta

peaks = bta.rolling_volume_peak(bars.volume, length=14, lookahead=False)
fractals = bars.bta.strict_fractals(length=5, lookahead=False)
pipe = bta.IndicatorPipeline(lookahead=False)
pipe.add("volatility_meter", length=10, prefix="short")
pipe.add("volatility_meter", length=25, prefix="long")
features = pipe.run(bars.copy(), show_progress=False)
```

## Verification

Run the following from the development checkout with local PineTS 0.13.2.
Set `ARCHIVE` to the SQLite archive and `DATASETS` to the local JSON market
directory described in the [discovery guide](../indicator-discovery-uniqueness/README.md).
Add `--extended` for the five-dataset group C check below. Omit `--datasets` to run only the synthetic checks and source identity check.

```bash
python tools/validate_expansion_005.py --archive "$ARCHIVE" --datasets "$DATASETS"
python -m pytest -q tests/test_expansion_005.py
python tools/indicator_baselines.py compare
python tools/generate_type_stubs.py --check
```

| Phase | Decision or check |
|---|---|
| A | Freeze the 51 remaining candidates across groups A–E. |
| B | Verify archive revision and digest for all 51. Keep the [required mappings](sources.json) for replay. |
| C | Check notices, attribute original authors and retain source links in docstrings. |
| D | Compare matched settings, existing calculations and plotted outputs. Review the eleven exclusions below. |
| E | Define numeric outputs, separate raw markers from filtered signals, omit chart styling. |
| F | Implement 14 trend, 9 volatility, 8 momentum, 5 volume and 4 candle functions. |
| G | Register package exports, browser methods, accessor, pipeline, type stubs and overlap mappings. |
| H | Check alignment, duplicate labels, nulls, constant series, zero denominators and non-mutation. |
| I | Test prefix stability, replaced future candles, strict ties and delayed fractal confirmation. |
| J | Compare the [independent array formulas](../../tools/expansion_005_reference.py) on 1,300 synthetic bars. |
| K | Run [PineTS calculation studies](../../tools/validate_expansion_005.py) and the separate local source replay. |
| L | Keep the 381 prior records and all 1,063 prior output hashes. Review exactly 40 additions. |
| M | Run examples, smoke tests, the complete suite and selective candidate checks. |
| N | Update the guide, browser catalog, change log and selective release list. |
| O | Record the validation scope and outstanding limitations below. |

### Validation boundary

All 80 [default and alternate configurations](../../tests/fixtures/expansion_005.json)
reached [V3](../../documentation/validation_levels.md) on the synthetic study.
Both signal states occur for each configuration. Independent studies compute
the numeric formulas separately from the original graphical scripts. They use
explicit weighted averages for Hull, scaled reciprocals for harmonic means and
separate crossing series to avoid short-circuit evaluation. The Hull windows
follow the archived local compiler convention. Compare the four-decimal
truncation rule only on new continuous outputs. Require exact event timing
and missing positions. Reviewed baselines use absolute tolerance 1e-9, zero
relative tolerance and separate SHA-256 checks.

The archive option checks one selected output per port on the last 600 of
1,500 candles for BTC/USDT daily and four-hour bars and ETH/USDT daily bars.
All 120 checks passed. An additional full-history diagnostic found differences
on startup for two selected outputs. On the first bar the archive engine
emitted a return from resistance without a prior touch (three series). For
Trigrams it returned two missing Earth flags on one series. Bamboo TA and
the independent studies emit zero until a signal is knowable. These are open
archive-engine differences outside the scored window. Keep them separate
from the V3 study result. Native chart verification (V4) and strategy replay
(V5) remain pending.

For group C, a separate check used all available rows except the last on the
same three datasets plus SOL/USDT and BNB/USDT daily. It compared 22,861
rows per selected output. The 1,940 inclusive volume peaks, 1,211 current-band
long entries, 689 Fibonacci buys and 723 range re-entry sells agreed exactly
after correcting the full-window warm-up for v6 extrema. Native TradingView
exports were not used.

## Implemented calculations

| Archive ID | Function | Calculation |
|---|---|---|
| 636 | [`rolling_pivot_range`](../../bamboo_ta/trend/rolling_pivot_range.py) | Use lagged typical price and its reflection across the pivot from the high-low midpoint. Require two consecutive closes beyond the respective lines. The lines may reverse order. |
| 657 | [`candle_pivot_stops`](../../bamboo_ta/trend/candle_pivot_stops.py) | Shift typical price and candle range. Preserve the source labels with downside above and upside below the pivot. |
| 1266 | [`price_delta_signals`](../../bamboo_ta/momentum/price_delta_signals.py) | Flag one-bar absolute price changes reaching positive or negative thresholds. Both parameters are magnitudes. |
| 2026 | [`fibonacci_volatility_bands`](../../bamboo_ta/volatility/fibonacci_volatility_bands.py) | Average high-based upper and low-based lower deviation bands for Fibonacci windows 5 through 144. |
| 4293 | [`dual_fibonacci_ranges`](../../bamboo_ta/trend/dual_fibonacci_ranges.py) | For each horizon interpolate from the minimum open to the maximum close. Column suffixes are thousandths of the range. |
| 4583 | [`triple_fibonacci_zones`](../../bamboo_ta/trend/triple_fibonacci_zones.py) | Project paired 61.8 and 38.2 percent retracements over three horizons. |
| 5170 | [`triple_average_entries`](../../bamboo_ta/trend/triple_average_entries.py) | A slow crossing qualifies directly. A fast crossing requires matching average order. The filter average has separate crossings. |
| 5631 | [`box_retracement`](../../bamboo_ta/trend/box_retracement.py) | Interpolate the trailing closing range at 50, 78.6, 61.8, 38.2 and 21.4 percent. |
| 22204 | [`gary_oscillator`](../../bamboo_ta/volume/gary_oscillator.py) | Volume-weight the volume-scaled percentage candle body relative to the sum of open and close. |
| 33454 | [`slow_stochastic_exits`](../../bamboo_ta/momentum/slow_stochastic_exits.py) | Smooth range position twice with equal simple windows. Detect upward 20 and downward 80 crossings on the final line. |
| 62141 | [`breakeven_failure`](../../bamboo_ta/trend/breakeven_failure.py) | Discount current and lagged close by a percentage and flag closes below the prior level. |
| 80190 | [`open_close_trigger`](../../bamboo_ta/trend/open_close_trigger.py) | Detect crossings between equally smoothed close and open. |
| 80555 | [`candle_trigrams`](../../bamboo_ta/candles/candle_trigrams.py) | Read three candle directions oldest first. Non-flat dojis count as yin and zero-range dojis match neither direction. |
| 80815 | [`vulture_bands`](../../bamboo_ta/volume/vulture_bands.py) | Place two pairs of population deviation bands around the rolling mean of volume per unit of candle range. |
| 82765 | [`fibonacci_deviation_bands`](../../bamboo_ta/volatility/fibonacci_deviation_bands.py) | Place symmetric bands at 38.2, 61.8 and 100 percent of the scaled population deviation from the mean. |
| 84298 | [`urika_relative_price`](../../bamboo_ta/momentum/urika_relative_price.py) | Subtract the trailing mean from close. Track shrinking absolute distance and crossings of zero. |
| 84456 | [`slope_vortex`](../../bamboo_ta/momentum/slope_vortex.py) | Divide distances from trailing extremes by the window length and average the slopes. |
| 84714 | [`rolling_volume_peak`](../../bamboo_ta/volume/rolling_volume_peak.py) | Compare current volume with the inclusive maximum. Ties qualify after a full window. |
| 87985 | [`moving_average_divergence`](../../bamboo_ta/momentum/moving_average_divergence.py) | Calculate price minus short average, medium minus short and long minus medium. |
| 89311 | [`current_band_crossings`](../../bamboo_ta/volatility/current_band_crossings.py) | Compare both prior and current close with the current basis for entries and current inner bands for exits. Outer bands use twice the width. |
| 91278 | [`harmonic_system`](../../bamboo_ta/trend/harmonic_system.py) | Cascade six harmonic averages starting at the previous close. Cross the minimum of stages one through three above the maximum of four through six. For sells compare stages one and two against three and four. |
| 92486 | [`hammer_range_signals`](../../bamboo_ta/candles/hammer_range_signals.py) | Require a dominant lower wick over 40 percent at a trailing low. Separate nondecreasing range from contraction. Compare volume to the prior average. |
| 96337 | [`alligator_reclaim`](../../bamboo_ta/trend/alligator_reclaim.py) | Apply three unshifted simple averages to median price. Require strict reclaim of the teeth against the ordered stack. |
| 96770 | [`support_resistance_crossings`](../../bamboo_ta/trend/support_resistance_crossings.py) | Move the trailing high down and the trailing low up by a percentage. Detect close crossing above adjusted support or below adjusted resistance. |
| 101134 | [`candle_details`](../../bamboo_ta/candles/candle_details.py) | Measure upper shadow, absolute body and lower shadow. Optional trailing smoothing defaults to one bar. |
| 107446 | [`fibonacci_range_signals`](../../bamboo_ta/trend/fibonacci_range_signals.py) | Project 38.2, 50 and 61.8 percent of the trailing range and detect outward close crossings. |
| 109550 | [`volatility_meter`](../../bamboo_ta/volatility/volatility_meter.py) | Average absolute close differences then apply a second simple average. |
| 113675 | [`hull_spread_oscillator`](../../bamboo_ta/momentum/hull_spread_oscillator.py) | Subtract slow from fast Hull averages of median price. Floor both half and square-root windows as in the local archive engine. |
| 115093 | [`volume_flag`](../../bamboo_ta/volume/volume_flag.py) | Flag volume strictly above a multiple of the previous candle. Preserve the alert regardless of chart visibility. |
| 115280 | [`oscillating_snake`](../../bamboo_ta/momentum/oscillating_snake.py) | Average positive high changes and negative low changes separately then take their midpoint. |
| 117857 | [`strict_fractals`](../../bamboo_ta/trend/strict_fractals.py) | Compare the center against every neighbor in a three or five candle window. Reject ties and publish on confirmation. |
| 118917 | [`stochastic_distance`](../../bamboo_ta/momentum/stochastic_distance.py) | Locate the previous close in the current range. Subtract the average of three previous positions. |
| 122818 | [`relative_range_zones`](../../bamboo_ta/volatility/relative_range_zones.py) | Compare smoothed high-relative range in percent against three multiples of the long average. |
| 127051 | [`historical_volatility_cross`](../../bamboo_ta/volatility/historical_volatility_cross.py) | Annualize population deviations of log returns as percentages and detect crossings. |
| 129443 | [`range_reentry_signals`](../../bamboo_ta/volatility/range_reentry_signals.py) | Detect a return through the lower band from below or through the upper band from above. Ignore decorative target levels. |
| 130635 | [`extreme_engulfing`](../../bamboo_ta/candles/extreme_engulfing.py) | Require a reversal beyond the previous open with body magnitude at least the factor times the previous body. Combine each raw flag with its prior close extreme in the current window. |
| 132141 | [`high_low_cloud`](../../bamboo_ta/volatility/high_low_cloud.py) | Offset the median price mean by each of three trailing high-low ranges. |
| 133523 | [`smoothed_volume_roc`](../../bamboo_ta/volume/smoothed_volume_roc.py) | Smooth percentage volume change over a lag with a simple average. |
| 133650 | [`range_return_signals`](../../bamboo_ta/trend/range_return_signals.py) | Use closing extrema. Flag the first bar after a wick ceases touching resistance or support, plus midpoint crossings. |
| 134919 | [`spread_deviation_bands`](../../bamboo_ta/volatility/spread_deviation_bands.py) | Place two pairs of population deviation bands around the rolling mean of candle range. |

## Eleven candidates without new functions

The local comparison checked 29 numeric channels across the three discovery
datasets. Plotted colors, text labels and chart shifts are outside the contract.
The recipes below describe the source defaults. They do not assign validation levels.

| ID | Script | Reason and default calculation |
|---|---|---|
| 2752 | HL-Average | Use `rolling_range_midpoint` with length 70. |
| 3637 | High/Low Indicator | Take the high from a 28-bar midpoint channel and the low from a 55-bar channel. |
| 4598 | Ratio MA100/MA200 | Divide 100-bar by 200-bar simple close averages. Time affects unused intermediate calculations. |
| 5447 | PowerLine | Shift the 42-bar midpoint channel forward one bar. |
| 5686 | Hi-Lo Trend Bars | Subtract two price units from both the 15-bar highest close and the 5-bar lowest close. |
| 5591 | Pivot Crossover | Use typical price and its one- and two-bar lags. The script plots three lines. |
| 35700 | Trend SNEK | Shift the 10-bar midpoint channel forward one bar. The archive lacks an author notice. |
| 88141 | Volume 2.0 | Apply population Bollinger bands to volume with length 14 and widths one and two. |
| 102936 | VPA Volume | Raw volume and an optional 60-bar average. Other states control colors only. |
| 5072 | Position Sizing Calculator | The line is a 12-bar minimum close. Sizing exists only in label text. A separate risk contract is needed for zero distance and position rounding. |
| 89219 | Strength Oscillator | The script supplies both 21 and 13 as defaults. The archive engine uses 13 for the mean two-bar change divided by mean candle range. Verify the intended setting before adopting it. |
