# Bamboo TA — Pine Script Indicator Expansion 008

The 100 calculations use ordered, closed candles. See the [catalog](../../documentation/indicators.md)
for formulas, names, credits, initialization, settings and individual examples.
For a DataFrame with lowercase OHLCV columns, these routes expose the same score.

```python
import bamboo_ta as bta

direct = bta.faith_indicator(df.high, df.low, df.volume, length=12)
accessor = df.bta.faith_indicator(length=12)
pipeline = bta.IndicatorPipeline(lookahead=False)
pipeline.add("faith_indicator", length=12)
features = pipeline.run(df.copy(), show_progress=False)
```

## Review and reproduction

| Phase | Scope |
| --- | --- |
| A | Freeze the 100 selected archive IDs in the table below. |
| B | Verify revision and SHA-256 against [source identities](sources.json). |
| C | Check source notices and credit authors in each module. |
| D | Compare overlapping outputs and share common window calculations. |
| E | Isolate closed-bar numerical outputs. Exclude drawings, order placement and alert delivery. |
| F | Specify defaults, alternate settings, column order and discrete outputs in the [cases](../../tests/fixtures/expansion_008.json). |
| G | Implement Series inputs, category exports and module smoke tests. |
| H | Exercise direct, accessor and pipeline calls. Generate type stubs. |
| I | Test index handling, missing data, offsets and boundary conditions in [regressions](../../tests/test_expansion_008.py). |
| J | Compare independent [numerical formulas](../../tools/expansion_008_reference.py) on synthetic and daily BTC data. |
| K | Replay calculation studies through PineTS 0.13.2 for both configurations. |
| L | Test truncated histories and changed future candles. Require exact event timing. |
| M | Review baseline additions and check all previously approved output hashes. |
| N | Refresh the catalog and validate the documented calls. |
| O | Run the full tests and selective delivery preview on dev. |

Run these commands from the development checkout with the local archive and PineTS installed.

```bash
python tools/validate_expansion_008.py --archive "$ARCHIVE"
python -m pytest -q tests/test_expansion_008.py
python tools/indicator_baselines.py compare
python tools/prepare_main.py --check
```

V3 passed for both configurations of every calculation on 1,300 synthetic bars.
The independent engine runs [isolated studies](../../tools/validate_expansion_008.py).
Coverage excludes the full chart scripts, native TradingView exports (V4) and strategy replay (V5).
The separate BTC test compares the formulas on 1,499 daily bars. Rare events can be absent
on that series. The synthetic checks exercise signal transitions.

## Interpretation and boundaries

- Faith Indicator grades the mean signed flow. At fixture positions 1276 and 1460, equal
  buyer and seller totals yield zero. Subtracting separately rounded rolling means in
  the local converter produced two spurious positive grades.
- Predictive Weighted Average requires a prior active state for an exit. The local
  converter treated missing initial history as active and emitted a first-bar exit.
- Liquidity Sweeps and Liquidity Rejection Targets share default triggers. Count them
  once. Use the latter's risk and target levels only on the matching trigger.
- Candle Spread Oscillator and Hull Candle Strength share a body calculation at equal
  lengths. Their units, default smoothing windows and crossing rules differ.
- Rolling Quartiles uses the clamped midpoint rank `n*q - 0.5`. Trend Shift suppresses
  crossings when the RSI window has effectively zero dispersion.
- The ATR probability score is a descriptive historical measure. It has no probability calibration.

## Calculation index

| # | Archive ID | Category | Function | Calculation |
| ---: | ---: | --- | --- | --- |
| 1 | 117858 | volume | [faith_indicator](../../bamboo_ta/volume/faith_indicator.py) | Grade expanding-volume highs versus lows using peak-normalized volume and signed tiers. |
| 2 | 118995 | momentum | [amazing_oscillator](../../bamboo_ta/momentum/amazing_oscillator.py) | Center Wilder RSI of the 5 minus 34 midpoint spread and flag returns through minus or plus 30. |
| 3 | 96260 | trend | [max_gain_loss](../../bamboo_ta/trend/max_gain_loss.py) | Measure percentage excursions from trailing extremes and express them on reverse bases. Both losses are magnitudes. |
| 4 | 2530 | candles | [displacement_gap](../../bamboo_ta/candles/displacement_gap.py) | Confirm an unusually large previous body only when the current candle completes a directional gap. |
| 5 | 114523 | trend | [liquidity_sweeps](../../bamboo_ta/trend/liquidity_sweeps.py) | Detect intrabar breaches that close back inside the last confirmed swing levels. Wait right bars for each pivot. |
| 6 | 127231 | trend | [liquidity_rejection_targets](../../bamboo_ta/trend/liquidity_rejection_targets.py) | Compute per-candle distances to low and high stops and reward targets from close. Use targets only on the corresponding confirmed sweep. No trades are simulated. |
| 7 | 103189 | candles | [short_term_reversals](../../bamboo_ta/candles/short_term_reversals.py) | Test closing price reversals using the outer zone percent of each range and the previous high and low. |
| 8 | 100213 | trend | [triangle_breakout](../../bamboo_ta/trend/triangle_breakout.py) | Check three nested prior close ranges for contraction before a rise of at least two percent. |
| 9 | 91996 | volume | [volume_trend_sentiment](../../bamboo_ta/volume/volume_trend_sentiment.py) | Scale detrended body per volume by twice its population deviation and smooth the result. |
| 10 | 2252 | cycles | [hurst_pivot_cycles](../../bamboo_ta/cycles/hurst_pivot_cycles.py) | Mark confirmed swing lows at the first three dyadic scales. Confirmation takes one full depth on the right at each scale. |
| 11 | 128418 | cycles | [fractal_leg_ratios](../../bamboo_ta/cycles/fractal_leg_ratios.py) | Measure XABCD leg ratios at alternating strict five-point turns. Wait two strides for confirmation and never backdate. |
| 12 | 80582 | volume | [volume_per_point](../../bamboo_ta/volume/volume_per_point.py) | Measure volume per price unit and its trailing average. A zero range is undefined. |
| 13 | 92509 | candles | [redk_bar_strength](../../bamboo_ta/candles/redk_bar_strength.py) | Separate the eight directional bar scores for location, body, two-bar movement, true range and volume. Treat relative body spreads up to 1e-9 as flat. Exclude custom table weights. |
| 14 | 3400 | volatility | [rolling_quartiles](../../bamboo_ta/volatility/rolling_quartiles.py) | Interpolate at clamped sample midpoints for quartiles of trailing closes and report their interquartile spread. |
| 15 | 4824 | momentum | [velocity_acceleration_jerk](../../bamboo_ta/momentum/velocity_acceleration_jerk.py) | Difference closes three times at the same lag. Units are price changes without time normalization. |
| 16 | 135742 | trend | [extreme_age_cross](../../bamboo_ta/trend/extreme_age_cross.py) | Compare ages of fresh two-window lows and highs and flag changes in their ordering. |
| 17 | 101265 | trend | [ema_high_cross](../../bamboo_ta/trend/ema_high_cross.py) | Compare highs against the closing EMA. The source conditions use the EMA alone despite the RSI title. |
| 18 | 80500 | volume | [volume_body_surge](../../bamboo_ta/volume/volume_body_surge.py) | Combine abnormal volume and body expansion with the direction of the close. Exclude order management. |
| 19 | 120530 | momentum | [rsi_pullback_memory](../../bamboo_ta/momentum/rsi_pullback_memory.py) | Accept high-price RSI midpoint crosses only after a recent 80 or 20 excursion. |
| 20 | 3190 | momentum | [price_deviation_reversal](../../bamboo_ta/momentum/price_deviation_reversal.py) | Smooth percentage EMA displacement and estimate outer reversal levels with population dispersion. |
| 21 | 106524 | volatility | [atr_price_distance](../../bamboo_ta/volatility/atr_price_distance.py) | Express absolute distance from the closing mean in Wilder ATR units. |
| 22 | 1352 | volume | [volume_spread_events](../../bamboo_ta/volume/volume_spread_events.py) | Compare volume to a prior candle and classify quiet bodies and high-volume closes at range extremes. |
| 23 | 111999 | volatility | [vix_spike_reversal](../../bamboo_ta/volatility/vix_spike_reversal.py) | Detect returns below the average of peak upside and downside excursions. |
| 24 | 1072 | volatility | [dual_bollinger_average](../../bamboo_ta/volatility/dual_bollinger_average.py) | Track nested half and full population deviation bands in the default simple average mode. |
| 25 | 84386 | volatility | [exhaustion_rebound](../../bamboo_ta/volatility/exhaustion_rebound.py) | Combine prior ATR-adjusted low extremes with lagged volatility. Preserve the chart zero seeds and scaled rebound. |
| 26 | 127404 | volume | [volume_spike_rsi](../../bamboo_ta/volume/volume_spike_rsi.py) | Gate first entries into RSI extremes with a simultaneous volume spike. |
| 27 | 89656 | candles | [engulfing_sweeps](../../bamboo_ta/candles/engulfing_sweeps.py) | Flag a range sweep with a close beyond the prior open. The two sides are independent. |
| 28 | 106747 | momentum | [dual_rsi_smoother](../../bamboo_ta/momentum/dual_rsi_smoother.py) | Amplify two smoothed RSI distances from 50 and clamp both to the oscillator range. |
| 29 | 111515 | candles | [three_bar_triangle](../../bamboo_ta/candles/three_bar_triangle.py) | Require interior candles strictly inside the anchor then confirm a directional close beyond the previous range. |
| 30 | 108682 | trend | [jim_berg_volatility](../../bamboo_ta/trend/jim_berg_volatility.py) | Compute Jim Berg entry and exit levels, a rolling volatility stop and a high EMA target. |
| 31 | 103965 | volatility | [atr_caterpillar](../../bamboo_ta/volatility/atr_caterpillar.py) | Track single and double ATR boundaries around the closing average. |
| 32 | 4187 | volatility | [range_spike_ladder](../../bamboo_ta/volatility/range_spike_ladder.py) | Return the two highest spike envelopes at three and four times the base period using simple true range without first-bar fallback. |
| 33 | 109131 | trend | [heikin_pivot_trail](../../bamboo_ta/trend/heikin_pivot_trail.py) | Capture swing extremes on Heikin Ashi changes and trail the prior confirmed level, with zero initialization. |
| 34 | 98587 | momentum | [effective_velocity](../../bamboo_ta/momentum/effective_velocity.py) | Double smooth close velocity to compare its turns with price. No automatic divergence pairing. |
| 35 | 107119 | volume | [volume_reversals](../../bamboo_ta/volume/volume_reversals.py) | Look for a reversal after consecutive one-sided bodies with volume between the prior two observations. |
| 36 | 110200 | trend | [trend_sentiment](../../bamboo_ta/trend/trend_sentiment.py) | Smooth the fraction of rising closes twice, treating an unobserved first change as zero. |
| 37 | 98007 | volatility | [z_trend_channel](../../bamboo_ta/volatility/z_trend_channel.py) | Gate smoothed typical-price z-score reentries with the exponentially smoothed change. |
| 38 | 988 | momentum | [cyclic_exhaustion](../../bamboo_ta/momentum/cyclic_exhaustion.py) | Repeat exhaustion markers at multiples of two run lengths against the close four bars ago. |
| 39 | 125182 | momentum | [log_wilder_shift](../../bamboo_ta/momentum/log_wilder_shift.py) | Compare the natural logarithm of Wilder price one and four bars back. |
| 40 | 106685 | trend | [support_resistance_trail](../../bamboo_ta/trend/support_resistance_trail.py) | Ratchet the last rolling low and high until breached and select the active side. Initial direction is positive. |
| 41 | 97662 | volume | [volume_pump_wave](../../bamboo_ta/volume/volume_pump_wave.py) | Divide volume plus dispersion by twice dispersion and detect crossings above three wave deviations. |
| 42 | 82089 | momentum | [rolling_sharpe_oscillator](../../bamboo_ta/momentum/rolling_sharpe_oscillator.py) | Scale mean log return over population volatility by the square root of 365 and apply EMA smoothing. Assumes zero risk-free rate. |
| 43 | 5427 | volume | [volume_climax](../../bamboo_ta/volume/volume_climax.py) | Require a half-range body, twice chart ATR, a doubled previous range and a three-bar volume surge. |
| 44 | 111921 | volatility | [wilder_weighted_channel](../../bamboo_ta/volatility/wilder_weighted_channel.py) | Offset separately weighted highs and lows by two and two and a half Wilder ATR units. |
| 45 | 2539 | trend | [directional_sentiment_line](../../bamboo_ta/trend/directional_sentiment_line.py) | Compare closes with trailing extremes of the average high and low. |
| 46 | 112831 | candles | [donchian_wicks](../../bamboo_ta/candles/donchian_wicks.py) | Compare wicks with carried bullish highs and bearish lows, preserving initial zero levels. |
| 47 | 4761 | candles | [volume_star_reversal](../../bamboo_ta/candles/volume_star_reversal.py) | Require a large body, displaced small body and high-volume recovery through the first midpoint. |
| 48 | 90035 | candles | [centered_candles](../../bamboo_ta/candles/centered_candles.py) | Average high, low and close offsets from each candle midpoint without moving observations in time. |
| 49 | 96117 | volume | [closing_volume_filter](../../bamboo_ta/volume/closing_volume_filter.py) | Separate two small close changes from high volume with a firm close. |
| 50 | 86422 | trend | [elder_impulse_snapshot](../../bamboo_ta/trend/elder_impulse_snapshot.py) | Require aligned slopes of two MACD histograms and two closing EMAs on a single timeframe. |
| 51 | 81191 | candles | [candle_range_reversal](../../bamboo_ta/candles/candle_range_reversal.py) | Require a failed extension through a prior directional candle followed by a close through its settlement. |
| 52 | 91280 | volume | [volume_momentum_index](../../bamboo_ta/volume/volume_momentum_index.py) | Adjust normalized momentum by bounded directional volume, normalize against the absolute peak and smooth twice. |
| 53 | 95931 | candles | [roc_candles](../../bamboo_ta/candles/roc_candles.py) | Compute percentage change of each OHLC input against its own lag. These four rates need not form a price candle. |
| 54 | 100443 | trend | [donchian_percent](../../bamboo_ta/trend/donchian_percent.py) | Locate the close inside its rolling closing range and compare two simple averages. |
| 55 | 114662 | momentum | [pivot_ema_separation](../../bamboo_ta/momentum/pivot_ema_separation.py) | Normalize the sum of three pivot EMA gaps by typical price. The middle EMA cancels algebraically. |
| 56 | 113603 | momentum | [accelerator_oscillator_plus](../../bamboo_ta/momentum/accelerator_oscillator_plus.py) | Compare the four source and signal smoothing pairs. The first suffix selects the spread method and the second the signal. The default EMA pair is the MACD histogram. |
| 57 | 1308 | candles | [consecutive_gap_displacement](../../bamboo_ta/candles/consecutive_gap_displacement.py) | Require two consecutive directional three-bar gaps and report after the specified delay. |
| 58 | 82763 | volatility | [true_range_quarter_channel](../../bamboo_ta/volatility/true_range_quarter_channel.py) | Classify closes beyond the inner quarter boundaries of a two-ATR channel. |
| 59 | 3320 | volume | [stopping_volume](../../bamboo_ta/volume/stopping_volume.py) | Detect bullish bodies below thirty percent of a wick on high volume. Preserve the bullish body condition on both sides. |
| 60 | 84434 | volatility | [bermaui_bands](../../bamboo_ta/volatility/bermaui_bands.py) | Locate smoothed price dispersion in its own reversed trailing range. The index is a fraction. |
| 61 | 3757 | candles | [popgun_pattern](../../bamboo_ta/candles/popgun_pattern.py) | Identify an inside candle engulfed by the current range. Equality counts on either edge. No target execution. |
| 62 | 80571 | momentum | [raschke_compass](../../bamboo_ta/momentum/raschke_compass.py) | Combine changes in percentage ROC with a prior-close momentum projection. Report the two chart direction rules as discrete events. |
| 63 | 2678 | momentum | [body_swing_oscillator](../../bamboo_ta/momentum/body_swing_oscillator.py) | Track smoothed signed bodies against a much slower envelope of their absolute amplitude. |
| 64 | 82184 | momentum | [triple_momentum](../../bamboo_ta/momentum/triple_momentum.py) | Sum three percentage rates and flag crossings above four and below minus one. |
| 65 | 129472 | candles | [pipe_reversals](../../bamboo_ta/candles/pipe_reversals.py) | Require next-bar close confirmation after the first qualifying pair of overlapping wide candles near similar lows or highs. The bottom midpoint window stays at ten. |
| 66 | 3993 | trend | [predictive_weighted_average](../../bamboo_ta/trend/predictive_weighted_average.py) | Extrapolate a double weighted OHLC average and apply the source trigger weights of five, three and two. |
| 67 | 89520 | volatility | [intrabar_excursions](../../bamboo_ta/volatility/intrabar_excursions.py) | Measure positive high and negative low excursions from the prior settlement in percent. |
| 68 | 82156 | momentum | [long_short_momentum](../../bamboo_ta/momentum/long_short_momentum.py) | Contrast absolute price moves at long and short horizons. |
| 69 | 126417 | momentum | [nested_rsi](../../bamboo_ta/momentum/nested_rsi.py) | Apply the same Wilder RSI successively to price, its RSI and the next oscillator. |
| 70 | 111393 | volume | [true_range_momentum_volume](../../bamboo_ta/volume/true_range_momentum_volume.py) | Scale momentum by average true range times average volume. True range starts on the second candle. |
| 71 | 134393 | volatility | [atr_probability_index](../../bamboo_ta/volatility/atr_probability_index.py) | Estimate the source tail score for an 8.5 ATR move from pooled highs and lows over at least eight bars. This approximation is not a calibrated probability. |
| 72 | 105192 | volatility | [exponential_deviation_width](../../bamboo_ta/volatility/exponential_deviation_width.py) | Divide the width of a two-sided exponential absolute deviation envelope by its EMA center. |
| 73 | 85161 | momentum | [momentum_burst](../../bamboo_ta/momentum/momentum_burst.py) | Combine daily-style percentage bursts on growing volume with a seven-bar average outside a five percent slow band. |
| 74 | 115424 | momentum | [kijun_oscillator](../../bamboo_ta/momentum/kijun_oscillator.py) | Normalize distance from the rolling high-low midpoint by the sum of close and midpoint. |
| 75 | 104413 | cycles | [pi_cycle_zscore](../../bamboo_ta/cycles/pi_cycle_zscore.py) | Standardize the short to long EMA ratio and cap both tails at 2.99. |
| 76 | 109088 | volume | [flow_weighted_volume_oscillator](../../bamboo_ta/volume/flow_weighted_volume_oscillator.py) | Smooth body-directed range-scaled volume and center it on rolling flow extremes before final smoothing. |
| 77 | 1271 | volatility | [atr_momentum](../../bamboo_ta/volatility/atr_momentum.py) | Identify volatility expansion when the short Wilder ATR exceeds its long counterpart. |
| 78 | 91988 | trend | [jkk_ranging_filter](../../bamboo_ta/trend/jkk_ranging_filter.py) | Measure absolute EMA separation in chart ATR units. Lower readings indicate closer averages. |
| 79 | 91944 | momentum | [price_acceleration_convergence](../../bamboo_ta/momentum/price_acceleration_convergence.py) | Compare centered Wilder averages of triple RSI and double their spread. |
| 80 | 96264 | trend | [volume_volatility_strength](../../bamboo_ta/trend/volume_volatility_strength.py) | Weight the signed ATR distance to the price EMA by relative exponential volume. |
| 81 | 89219 | momentum | [range_strength_oscillator](../../bamboo_ta/momentum/range_strength_oscillator.py) | Compare average price change with average candle range and track its simple signal. |
| 82 | 106724 | candles | [candle_spread_oscillator](../../bamboo_ta/candles/candle_spread_oscillator.py) | Hull smooth signed body fractions and flag zero crossings. |
| 83 | 93661 | volume | [waters_williams_accumulation](../../bamboo_ta/volume/waters_williams_accumulation.py) | Average normalized high-to-open and close-to-low distances. Volume is not an input. |
| 84 | 108058 | cycles | [normalized_ema_cycle](../../bamboo_ta/cycles/normalized_ema_cycle.py) | Normalize the EMA gap against its previous range and combine oscillator or price crosses with Hull slope. |
| 85 | 110959 | volatility | [volatility_zscore](../../bamboo_ta/volatility/volatility_zscore.py) | Standardize Wilder ATR using a rolling population deviation. The chart replaces undefined scores with zero. |
| 86 | 5037 | trend | [laguerre_filter](../../bamboo_ta/trend/laguerre_filter.py) | Filter the midpoint through four zero-seeded Laguerre stages and weight the inner pair twice by default. |
| 87 | 112754 | trend | [trend_shift_events](../../bamboo_ta/trend/trend_shift_events.py) | Require recent Stochastic RSI (RSI spans up to 1e-9 are flat), RSI and volume confirmations and emit only the first matching candle. |
| 88 | 94260 | trend | [pivot_structure_events](../../bamboo_ta/trend/pivot_structure_events.py) | Classify a new confirmed pivot against its predecessor. The right depth determines the confirmation delay. |
| 89 | 93571 | trend | [dual_volume_rma_bands](../../bamboo_ta/trend/dual_volume_rma_bands.py) | Build ATR bands around two volume-weighted Wilder typical prices. Exclude graphical trend coloring. |
| 90 | 113141 | trend | [confirmed_pivot_breakout](../../bamboo_ta/trend/confirmed_pivot_breakout.py) | Compare closing prices with confirmed pivot levels on their availability bars. No display offsets. |
| 91 | 85248 | trend | [hull_swing_points](../../bamboo_ta/trend/hull_swing_points.py) | Detect when Hull highs and lows equal their respective rolling extremes. |
| 92 | 4714 | volume | [volume_spike_direction](../../bamboo_ta/volume/volume_spike_direction.py) | Classify positive volume surprises reaching half the trailing maximum by body direction. Exclude zone drawings. |
| 93 | 131801 | volume | [volume_exhaustion](../../bamboo_ta/volume/volume_exhaustion.py) | Measure the positive part of the normalized difference between one and two Hull volume smoothings. |
| 94 | 94902 | trend | [redk_williams_channel](../../bamboo_ta/trend/redk_williams_channel.py) | Offset the trailing range midpoint by 2.236 chart ATR units. Exclude the display state. |
| 95 | 113252 | volatility | [median_deviation_channel](../../bamboo_ta/volatility/median_deviation_channel.py) | Center a channel on the nearest-rank median. Use the mean absolute deviation about the sample mean for width. |
| 96 | 84012 | momentum | [market_forecast_cluster](../../bamboo_ta/momentum/market_forecast_cluster.py) | Combine two smoothed stochastic horizons with a short asymmetric range score and mark clusters. |
| 97 | 80832 | trend | [adaptive_super_smoother](../../bamboo_ta/trend/adaptive_super_smoother.py) | Map price-change volatility to a 14 to 50 bar EMA and blend with a three-bar two-pole filter using ten-bar efficiency. |
| 98 | 116815 | trend | [guppy_group_oscillator](../../bamboo_ta/trend/guppy_group_oscillator.py) | Compare the mean of each five-EMA group as a percentage of close. Parameters set the outermost periods. |
| 99 | 121671 | candles | [hull_candle_strength](../../bamboo_ta/candles/hull_candle_strength.py) | Hull smooth signed candle fullness in percent. Compare it with the middle of its own two-deviation bands and flag crossings in the default unweighted mode. |
| 100 | 97394 | trend | [turbulence_alignment](../../bamboo_ta/trend/turbulence_alignment.py) | Compare the ordering of three simple averages at one, three and six times the base length. |
