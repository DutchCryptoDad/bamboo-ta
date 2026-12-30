# Bamboo TA — Pine Script Indicator Expansion 004

31 calculations from [discovery groups A–D](../indicator-discovery-uniqueness/README.md#formula-review-of-the-31-priority-candidates)
add 108 columns, including 24 signals. Bamboo TA now has 381 public functions.
Use aligned, chronological, closed candles. See the [function reference](../../documentation/indicators.md)
for warm-up, source attribution, parameters and labels.

```python
import bamboo_ta as bta

bands = bta.k_volatility_bands(bars.high, bars.low, bars.close, lookahead=False)
spread = bars.bta.heartbeat_momentum(prefix="spread", lookahead=False)
pipe = bta.IndicatorPipeline(lookahead=False)
pipe.add("double_roc", prefix="base")
pipe.add("double_roc", inner_length=8, prefix="fast")
features = pipe.run(bars.copy(), show_progress=False)
```

## Delivery and verification

| Phase | Result |
|---|---|
| A | Freeze the 31 priority candidates separately from the 52 research cases. |
| B | Verify [revision identities](sources.json) against the offline archive. |
| C | Check MPL notices and include attribution in each function. |
| D | Compare existing functions and keep named compositions in group D as requested. |
| E | Define inputs, rolling windows, missing values and signal timing. |
| F | Implement Series inputs and indexed DataFrame outputs in five categories. |
| G | Register package exports, browser entries, accessor methods, pipelines and stubs. |
| H | Exercise zero ranges, flat series, missing inputs, nullable data and alignment. |
| I | Test closed bars with shorter history and replacement future candles. |
| J | Compare independent [array formulas](../../tools/expansion_004_reference.py) for V2. |
| K | Execute independent PineTS studies for V3. |
| L | Review the additions against the old corpus and verify retained hashes. |
| M | Run examples, smoke tests and the regression suite. |
| N | Update the catalog, change log, overlap map and selective release rules. |
| O | Record the validation boundary and follow-up decisions below. |

Run from the checkout with the local archive and PineTS 0.13.2 installed.

```bash
python tools/validate_expansion_004.py --archive "$ARCHIVE"
# Optionally replay the three local discovery datasets as well.
python tools/validate_expansion_004.py --archive "$ARCHIVE" --datasets "$DATASETS"
python -m pytest -q tests/test_expansion_004.py
python tools/indicator_baselines.py compare
python tools/generate_type_stubs.py --check
```

Both [configurations per function](../../tests/fixtures/expansion_004.json) reached
[V3](../../documentation/validation_levels.md) on 1,300 synthetic candles. All
signals exercised both states. The verifier checks the original source hashes
and runs separately written calculation studies. These studies omit drawings,
chart shifts and alerts that duplicate numeric conditions. They use available
history for extrema and reconstruct linear percentiles from adjacent ranks.
SRI uses the negative plot, percentile 0.95 on a 0–100 scale and a potentially
unstable division near zero mean return. Use additional care with near-flat data.
A zero range yields missing MACI and zero split volume. Signals are available
on the calculation candle without chart offsets.

The optional archive check compares the original discovery output for each
function over the last 600 candles per market. It caught an initial SRI
interpolation error shared by the first three implementations. The correction
uses clamped midpoint ranks, independently checked with Hazen quantiles and
explicit percentile examples. All 31 discovery outputs now match on all three
markets. This check covers the selected series only. Rollover prices are
lagged inputs to the envelope, while the original chart advances the price plot.
Raw volume and the standalone SMA plot of Volume Breakout are available through
the input data and existing SMA function.

The new-value rule allows signed four-decimal truncation for continuous
values. Missing positions and signals require exact agreement. Approved
regressions retain absolute tolerance 1e-9 and zero relative tolerance.
Native TradingView exports (V4) and strategy replay (V5) remain unverified.

## Function index

| Group | Category | Function | Calculation |
|---|---|---|---|
| A | volatility | [`k_volatility_bands`](../../bamboo_ta/volatility/k_volatility_bands.py) | Center on the trailing range midpoint. Width uses the peak rolling population deviation. |
| A | volatility | [`distance_bands_oscillator`](../../bamboo_ta/volatility/distance_bands_oscillator.py) | Subtract Bollinger rails from Keltner rails and divide by close. EMAs start with full means of price and strict true range. |
| A | volatility | [`variation_oscillator`](../../bamboo_ta/volatility/variation_oscillator.py) | Subtract a rolling mean from the coefficient of variation expressed in percent. |
| A | volume | [`buy_sell_volume_period`](../../bamboo_ta/volume/buy_sell_volume_period.py) | Split volume by close location. Flat candles contribute zero on each side. Sum the trailing allocations. |
| A | momentum | [`heartbeat_momentum`](../../bamboo_ta/momentum/heartbeat_momentum.py) | Compare the moving average spread to symmetric multiples of its own population deviation. |
| B | trend | [`moving_average_ratio_extremes`](../../bamboo_ta/trend/moving_average_ratio_extremes.py) | Divide close by the OHLC4 mean. Track range, midpoint and fitted regression endpoint. |
| B | trend | [`rollover_lte`](../../bamboo_ta/trend/rollover_lte.py) | Compare current price with two past prices. Bound the lagged prices and their two moving averages. |
| B | trend | [`averager`](../../bamboo_ta/trend/averager.py) | Divide the trailing high-low span into six intervals. Fast and slow averages determine direction. |
| B | volatility | [`grid_trading_delta`](../../bamboo_ta/volatility/grid_trading_delta.py) | Multiply prior close by the larger of half mean relative true range and twice the fee rate. |
| B | volatility | [`aegis_quantum_volatility_band`](../../bamboo_ta/volatility/aegis_quantum_volatility_band.py) | Build two pairs of deviation rails. Compare relative inner width to its scaled average. Breakout events do not require a squeeze. |
| C | momentum | [`moving_average_contrarian_indicator`](../../bamboo_ta/momentum/moving_average_contrarian_indicator.py) | Rescale close minus its moving average to 0–100 over the trailing distance range, then average. |
| C | volume | [`closing_range`](../../bamboo_ta/volume/closing_range.py) | Extend a fully gapped bar to the prior range edge when enabled. Center close location and optionally weight by volume. |
| C | volatility | [`statistical_reliability_index`](../../bamboo_ta/volatility/statistical_reliability_index.py) | Negate the weighted return percentile, normalized price bias and inverted relative deviation. The percentile uses 0–100 units (0.95, not 95). |
| C | trend | [`urika_trend_strength`](../../bamboo_ta/trend/urika_trend_strength.py) | Measure absolute distance to the mean and both rails in units of scaled population deviation. Detect distance crossings. |
| C | volume | [`vffv`](../../bamboo_ta/volume/vffv.py) | Scale candle range per volume by 100, volume per rolling range by 1/1000 and volume per bar range by 1/10000. Divide the latter by the first. |
| C | momentum | [`logistic_equation`](../../bamboo_ta/momentum/logistic_equation.py) | Apply the logistic transform in both directions to lagged price change using trailing range as capacity. |
| D | volume | [`directional_volume_average`](../../bamboo_ta/volume/directional_volume_average.py) | Average volume separately for bullish and bearish candles. Dojis contribute zero to both. |
| D | volume | [`high_liquidity_threshold`](../../bamboo_ta/volume/high_liquidity_threshold.py) | Scale mean volume by the threshold percentage. Compare volume to this level and smooth the level. |
| D | volume | [`value_traded_per_day`](../../bamboo_ta/volume/value_traded_per_day.py) | Multiply OHLC4 by volume and smooth over bars. Daily turnover requires daily candles. |
| D | momentum | [`stochastic_trading_signals`](../../bamboo_ta/momentum/stochastic_trading_signals.py) | Cross smoothed stochastic K and D with both strictly below 20 or above 80. |
| D | candles | [`wick_size`](../../bamboo_ta/candles/wick_size.py) | Subtract absolute body size from candle range. Scale its simple moving average. |
| D | momentum | [`double_roc`](../../bamboo_ta/momentum/double_roc.py) | Take a lagged difference of percentage ROC, without dividing by the earlier ROC. |
| D | momentum | [`roc_screener`](../../bamboo_ta/momentum/roc_screener.py) | Test whether percentage ROC reaches the sum of the two thresholds. |
| D | volatility | [`bollinger_band_crossings`](../../bamboo_ta/volatility/bollinger_band_crossings.py) | Signal crossings of either population deviation band in the same direction. |
| D | momentum | [`roc_alert`](../../bamboo_ta/momentum/roc_alert.py) | Detect ROC crossing above the positive threshold or below its negative counterpart. |
| D | volatility | [`hg_standard_deviation`](../../bamboo_ta/volatility/hg_standard_deviation.py) | Track population deviation and its recent maximum. |
| D | volume | [`trailing_average_dollar_volume`](../../bamboo_ta/volume/trailing_average_dollar_volume.py) | Average close times base volume in quote currency units. |
| D | volume | [`volume_deviation_zones`](../../bamboo_ta/volume/volume_deviation_zones.py) | Classify volume using strict comparisons against its mean and upper population deviation band. |
| D | trend | [`rolling_range_midpoint`](../../bamboo_ta/trend/rolling_range_midpoint.py) | Track partial-window extremes and their halfway price from the first candle. |
| D | volume | [`volume_breakout_signals`](../../bamboo_ta/volume/volume_breakout_signals.py) | Require volume at least 1.5 times the previous bar and above average. Price relative to its mean determines direction. |
| D | volatility | [`volatility_measure`](../../bamboo_ta/volatility/volatility_measure.py) | Express bar range as a percentage of close and smooth with a simple average. |

## Follow-up decisions for 52 candidates

The discovery screen used BTC/USDT daily and four-hour candles and ETH/USDT
daily candles. Each replay used 1,500 observations with prefix and future
replacement checks at 750 and 1,200. Similarity uses the last 600 observations
per market and the weakest market score. The comparison screened numeric
outputs of 353 functions plus raw inputs. Another 28 lacked suitable bindings
or numeric outputs before channel filtering. This was a targeted parameter
screen against Bamboo defaults, without a new archive-wide peer ranking.

Of 52 scripts, 38 had inputs affecting the extracted graph. We varied one
setting at a time across 168 accepted alternatives, including lengths, thresholds,
source series and switches. Six variants had sparse or missing focus values.
The screen does not establish uniqueness, source parity or trading performance.

| Next action | Count | Archive IDs |
|---|---:|---|
| Review formulas next | 27 | 636, 2752, 4293, 4583, 5170, 5447, 5631, 5686, 33454, 62141, 80815, 82765, 84298, 84456, 88141, 96337, 96770, 109550, 115280, 117857, 118917, 122818, 132141, 133523, 133650, 134919, 35700 |
| Review fixed calculations separately | 14 | 2026, 4598, 5072, 22204, 80190, 87985, 92486, 127051, 657, 5591, 80555, 91278, 101134, 130635 |
| Inspect sparse events | 4 | 84714, 89311, 107446, 129443 |
| Check parameter overlap | 3 | 1266, 3637, 113675 |
| Reuse momentum acceleration | 1 | 136982 |
| Resolve settings or output selection | 3 | 89219, 102936, 115093 |

- Average Difference (136982) equals `momentum_acceleration(..., scale=True)`
  in price mode on complete windows. The sum of differences telescopes.
  Lengths 10, 13 and 16 matched exactly on all three series including warm-up.
- At alternate settings, 1266 resembled Increasing (0.831), 3637 resembled
  Chandelier Exit (0.972) and 113675 resembled Heartbeat Momentum (0.822).
  These are similarity scores for a single output.
- Script 89219 declares both 21 and 13 as defaults for the same average.
  Separate diagnostic replays matched the compiler at 13 and differed on all
  1,800 scored observations at 21. Confirm the source setting before porting.
- Disabling the average in 102936 removes the comparison series. Changing
  115093 alters other outputs while previous volume remains unchanged.
- Fixed graphs can still have display inputs. In 5072 the plotted value is
  a 12-bar low. The sizing calculation lives in a label outside that graph.
  The time setting of 4598 has no effect on the plotted ratio.
