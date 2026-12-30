# Pine Script Indicator Expansion 009

[Road to 1001](../road-to-1001/README.md) · [Indicator catalog](../../documentation/indicators.md)

This expansion exposes 100 closed-candle profiles in `bamboo_ta.pine_studies`.
The [source map](sources.json) pins archive IDs, revisions and SHA-256 digests.
Each module includes its author, source link, MPL-2.0 notice, formulas and examples.
The [profile contracts](../../tests/fixtures/expansion_009.json) define all 397
outputs, discrete columns and two parameter configurations per function.

## Calling a profile

Use ordered, aligned OHLCV bars. The direct and accessor methods return a table.
The pipeline keeps the unjoined result under the requested alias.

```python
import bamboo_ta as bta

levels = bta.double_donchian_pullback(df.high, df.low, inner=100, outer=300)
other = df.bta.double_donchian_pullback(inner=50, outer=150, prefix="short")
pipeline = bta.IndicatorPipeline(lookahead=False)
pipeline.add("double_donchian_pullback", alias="outer")
features = pipeline.run(df.copy(), show_progress=False)
original = pipeline.get_result("outer")
```

A leading zero in an event column is not evidence that its prerequisites are ready.
Use a full history for recursive filters. Plot offsets, drawing objects, notifications,
orders and secondary timeframes are outside the profiles. Read pivot values on
their confirmation bar, even when the chart draws a marker on the earlier extremum.
"Year" means a count of bars as defined by each source.

## Numerical scope

- Momentum Flow Stochastic uses full windows and carries its last location over a
  zero-width range. Normalized Momentum uses the available history of each lagged
  move. Its first finite move has zero range and maps to zero.
- VPA uses a 60-bar volume line and a separate 30-bar fallback for close location.
  Harkat's plotted series is the **average** of its two components. Long Wick Trial
  includes the four marker rules in addition to its underlying range spreads.
- Fractal Extension Anchors returns confirmed pivot levels and events. It excludes
  the chart's line arrays and projected extension sequences. Volatility Guppy
  exposes the price/range ratio and the 21, 24 and 200 EMA samples. Engulfing
  Strength covers the first three grades. CDC uses the default RSI branch.
- The short-cycle script compares the close to an inclusive maximum or minimum.
  Strictly exceeding these limits is impossible. The rollover signal is retained.
  Edward Dynamic Channel likewise excludes unreachable same-candle retests.
- The Taylor volume filter preserves raw volume while its Wilder mean warms up.
  Close Floor Position Size leaves units missing when risk per unit is zero.
  High Low POC is a range midpoint proxy. Gamma Inspired Walls uses price and
  true range only. Neither implies access to exchange order book or options data.
- Range normalization of RSI and RMI treats ties at the ninth decimal as a flat
  interval. Their stochastic smoothers require complete windows. The PineTS
  companion uses an unchanged strength ratio when both Wilder streams decay by
  the same multiplier on an unchanged price. This avoids numerical drift when
  re-normalizing flat windows. TMA variance starts on the first residual.
- Very large price-times-volume values can have a binary64 spacing above 1e-9.
  Price Weighted Volume Ribbon explicitly separates multiplication and addition
  to keep the arithmetic order stable across engines.

## Verification

Run the following from the development checkout with a local archive and PineTS
0.13.2 available under `.pine-env/node_modules/pinets`.

```bash
python tools/road_pine_validate.py --archive "$ARCHIVE"
python -m pytest -q tests/test_road_pine.py
python tools/indicator_baselines.py compare
```

The [array reference](../../tools/road_pine_reference.py) and the [PineTS studies](../../tools/road_pine_validate.py)
cover defaults and an alternative for each profile. The 1,300-bar synthetic fixture
includes four explicit breakout-and-pause sequences. The permanent tests also
compare with independent formulas on 1,499 daily BTC candles and test causality,
nullable inputs, duplicate labels, flat prices and interface behavior. The tests
use the new-indicator policy for continuous values and exact discrete comparisons.

### Separate archived-source review

Both optimized and unoptimized local compiler graphs were replayed on the daily BTC
fixture at the archived defaults. Each source had at least one varying output
matching a profile column within the new-indicator policy. The table identifies
one such comparison per profile. This is diagnostic evidence only. Additional
columns include internal variables, calculated levels, flags with a different
purpose from chart markers, or source branches that lack an independent plot.

The following differences from the local converter remain explicit.

- Aura Squeeze release and Donchian Extreme Age's bullish crossover are false
  on the first bar. The archived replay emitted a first-bar event despite the
  absence of a previous state.
- Trap Car Extremes emitted five additional ceiling events on rows 474, 475, 476,
  586 and 1280 (zero-based). The smoothed value was 100.00000000000001. Exact
  binary equality in the archived replay rejected it. The profile follows the
  nine-decimal Pine comparison convention. Its floor signal matched throughout.
- Squid Channel's expansion flag measures a widening onset. The chart alert also
  requires a price breakout. An expansion on row 457 did not meet that additional
  condition. The flag is not an entry instruction.
- VPE Candle Patterns has multiline hammer and shooting-star predicates. The
  local archive replay flagged all 744 rising-volume candles for both patterns.
  Applying the full wick, body and location conditions produced 23 hammers and
  24 shooting stars. The shared doji output matched the archive. The companion
  and independent formulas retain the full predicates.

All 200 configurations passed V3. Each method compared 1,012,356 nonmissing
observations, including 364,000 exact discrete comparisons. The maximum absolute
array-reference difference was 2.33e-10. PineTS required the four-decimal rule
on 336 continuous values. No discrete, timing or missing-value exception was made.

V3 applies to the isolated numerical studies only. A complete reproduction of each
original chart, direct TradingView evidence (V4) and strategy replay (V5) remain
outside this verification.

## Calculation index

| # | Archive | Function | Compared column | Archived plot or alert |
| ---: | ---: | --- | --- | --- |
| 1 | 102936 | [vpa_volume](../../bamboo_ta/pine_studies/vpa_volume.py) | `vpa_volume_baseline` | Volume MA |
| 2 | 5686 | [hi_lo_trend_bars](../../bamboo_ta/pine_studies/hi_lo_trend_bars.py) | `hi_lo_trend_bars_upper` | HHV |
| 3 | 5072 | [close_floor_position_size](../../bamboo_ta/pine_studies/close_floor_position_size.py) | `close_floor_position_size_floor` | Most significant low |
| 4 | 5591 | [pivot_crossover](../../bamboo_ta/pine_studies/pivot_crossover.py) | `pivot_pair_pivot` | current bar pivet |
| 5 | 109317 | [power_bar_ratio](../../bamboo_ta/pine_studies/power_bar_ratio.py) | `power_bar_ratio_power` | PB Ratio |
| 6 | 110385 | [volume_balance](../../bamboo_ta/pine_studies/volume_balance.py) | `volume_balance_buy` | Buying Volume |
| 7 | 118829 | [deltalex](../../bamboo_ta/pine_studies/deltalex.py) | `deltalex_delta` | Difference Value |
| 8 | 84582 | [close_trend_stochastic](../../bamboo_ta/pine_studies/close_trend_stochastic.py) | `close_trend_stochastic_score` | plot_11 |
| 9 | 87305 | [crash_finder](../../bamboo_ta/pine_studies/crash_finder.py) | `crash_finder_bear` | % change |
| 10 | 134014 | [momentum_flow_stochastic](../../bamboo_ta/pine_studies/momentum_flow_stochastic.py) | `momentum_flow_stochastic_fast` | %K (Fast Line) |
| 11 | 113529 | [top_bottom_age](../../bamboo_ta/pine_studies/top_bottom_age.py) | `top_bottom_age_bottom` | bottom |
| 12 | 104782 | [fibonacci_wick_rejection](../../bamboo_ta/pine_studies/fibonacci_wick_rejection.py) | `fibonacci_wick_rejection_support` | All Support Levels |
| 13 | 134055 | [smart_regression_signals](../../bamboo_ta/pine_studies/smart_regression_signals.py) | `smart_regression_signals_center` | Regression Line |
| 14 | 118220 | [ma_deviation_rate](../../bamboo_ta/pine_studies/ma_deviation_rate.py) | `ma_deviation_rate_rate` | devrate |
| 15 | 96917 | [swing_filter_ndos](../../bamboo_ta/pine_studies/swing_filter_ndos.py) | `swing_filter_ndos_score` | 指標系列 |
| 16 | 119624 | [trend_zone_averages](../../bamboo_ta/pine_studies/trend_zone_averages.py) | `trend_zone_averages_quick` | 50SMA |
| 17 | 119453 | [profit_trailing_stop](../../bamboo_ta/pine_studies/profit_trailing_stop.py) | `profit_trailing_stop_long_stop` | TS1 |
| 18 | 98865 | [relative_volume_breakout](../../bamboo_ta/pine_studies/relative_volume_breakout.py) | `relative_volume_breakout_mild` | Mild Volume Activity |
| 19 | 84324 | [zero_lag_lsma_turns](../../bamboo_ta/pine_studies/zero_lag_lsma_turns.py) | `zero_lag_lsma_turns_line` | ZLSMA |
| 20 | 130745 | [lumina_trend_channel](../../bamboo_ta/pine_studies/lumina_trend_channel.py) | `lumina_trend_channel_basis` | Midline |
| 21 | 5092 | [dip_buyer_levels](../../bamboo_ta/pine_studies/dip_buyer_levels.py) | `dip_buyer_levels_peak` | plot_23 |
| 22 | 1218 | [price_exhaustion](../../bamboo_ta/pine_studies/price_exhaustion.py) | `price_exhaustion_score` | Trend Exhaustion |
| 23 | 102410 | [double_donchian_pullback](../../bamboo_ta/pine_studies/double_donchian_pullback.py) | `double_donchian_pullback_top` | Inner Channel Upper |
| 24 | 112636 | [bull_bear_strength](../../bamboo_ta/pine_studies/bull_bear_strength.py) | `bull_bear_strength_up` | Bull |
| 25 | 136447 | [days_drop](../../bamboo_ta/pine_studies/days_drop.py) | `days_drop_mild` | pcDrop10Delta |
| 26 | 87730 | [squid_channel](../../bamboo_ta/pine_studies/squid_channel.py) | `squid_channel_upper` | Squid-up |
| 27 | 113524 | [marsi](../../bamboo_ta/pine_studies/marsi.py) | `marsi_quick` | RSI MA1 |
| 28 | 123112 | [aegis_prime_flow](../../bamboo_ta/pine_studies/aegis_prime_flow.py) | `aegis_prime_flow_flow` | Main Flow Oscillator |
| 29 | 109092 | [compact_range_breakout](../../bamboo_ta/pine_studies/compact_range_breakout.py) | `compact_range_breakout_buy` | plot_41 |
| 30 | 97938 | [strat_inside_sequences](../../bamboo_ta/pine_studies/strat_inside_sequences.py) | `strat_inside_sequences_three_one` | 3-1 Pattern |
| 31 | 87403 | [engulfing_band_trend](../../bamboo_ta/pine_studies/engulfing_band_trend.py) | `engulfing_band_trend_upper` | Upper Band |
| 32 | 99050 | [num_day_strength_index](../../bamboo_ta/pine_studies/num_day_strength_index.py) | `num_day_strength_index_strength` | 強度指數 |
| 33 | 85156 | [liquidity_flow_zones](../../bamboo_ta/pine_studies/liquidity_flow_zones.py) | `liquidity_flow_zones_top` | Buy Side Liquidity |
| 34 | 118122 | [midpoint_oscillation](../../bamboo_ta/pine_studies/midpoint_oscillation.py) | `midpoint_oscillation_quick` | 5 Min OSC |
| 35 | 120919 | [engulfing_strength](../../bamboo_ta/pine_studies/engulfing_strength.py) | `engulfing_strength_basis` | EMA |
| 36 | 130137 | [return_volatility_volume](../../bamboo_ta/pine_studies/return_volatility_volume.py) | `return_volatility_volume_width` | upper band |
| 37 | 84976 | [atr_expansion_direction](../../bamboo_ta/pine_studies/atr_expansion_direction.py) | `atr_expansion_basis` | plot_18 |
| 38 | 1154 | [multi_band_breakout](../../bamboo_ta/pine_studies/multi_band_breakout.py) | `multi_band_breakout_upper` | Upper |
| 39 | 247 | [trap_car_extremes](../../bamboo_ta/pine_studies/trap_car_extremes.py) | `trap_car_extremes_floor` | Buy Alert |
| 40 | 128899 | [three_four_bar_plays](../../bamboo_ta/pine_studies/three_four_bar_plays.py) | `three_four_bar_plays_bull_three` | 3-Bar Bull |
| 41 | 114386 | [short_cycle_rollover](../../bamboo_ta/pine_studies/short_cycle_rollover.py) | `short_cycle_rollover_peak` | Cycle High |
| 42 | 117077 | [close_location_pressure](../../bamboo_ta/pine_studies/close_location_pressure.py) | `close_location_pressure_buyers` | Area Buying |
| 43 | 80381 | [edward_dynamic_channel](../../bamboo_ta/pine_studies/edward_dynamic_channel.py) | `edward_dynamic_channel_upper` | Upper Channel |
| 44 | 87571 | [luminous_breakout_matrix](../../bamboo_ta/pine_studies/luminous_breakout_matrix.py) | `luminous_breakout_matrix_flow` | Volume Flow |
| 45 | 4115 | [directional_candle_streaks](../../bamboo_ta/pine_studies/directional_candle_streaks.py) | `directional_candle_streaks_positive_run` | Positive candles |
| 46 | 131206 | [dominant_directional_atr](../../bamboo_ta/pine_studies/dominant_directional_atr.py) | `datr_signal` | Dominant EMA |
| 47 | 5407 | [cdc_rsi_divergences](../../bamboo_ta/pine_studies/cdc_rsi_divergences.py) | `cdc_rsi_divergences_higher` | Higher High |
| 48 | 131447 | [ict_session_accumulation](../../bamboo_ta/pine_studies/ict_session_accumulation.py) | `ict_session_accumulation_gap` | Open vs Previous Close |
| 49 | 88939 | [long_wick_trial](../../bamboo_ta/pine_studies/long_wick_trial.py) | `long_wick_trial_strong` | Chaikin Cross Shapes |
| 50 | 136173 | [year_price_extremes](../../bamboo_ta/pine_studies/year_price_extremes.py) | `year_price_extremes_peak` | High |
| 51 | 112659 | [mac_zlsma](../../bamboo_ta/pine_studies/mac_zlsma.py) | `mac_zlsma_line` | plot_20 |
| 52 | 83451 | [strict_fractal_levels](../../bamboo_ta/pine_studies/strict_fractal_levels.py) | `strict_fractal_levels_peak` | F |
| 53 | 88020 | [vsa_volume_spread](../../bamboo_ta/pine_studies/vsa_volume_spread.py) | `vsa_volume_spread_spread` | plot_16 |
| 54 | 96436 | [fractal_extension_anchors](../../bamboo_ta/pine_studies/fractal_extension_anchors.py) | `fractal_extension_anchors_upper` | Up Fractal (Resistance) |
| 55 | 120689 | [historical_close_extremes](../../bamboo_ta/pine_studies/historical_close_extremes.py) | `historical_close_extremes_upper` | High/Low X Bars Line |
| 56 | 130933 | [bang_for_buck](../../bamboo_ta/pine_studies/bang_for_buck.py) | `bang_for_buck_value` | BFTB |
| 57 | 92328 | [pro_stochastics](../../bamboo_ta/pine_studies/pro_stochastics.py) | `pro_stochastics_quick` | K |
| 58 | 4669 | [atr_tail_bands](../../bamboo_ta/pine_studies/atr_tail_bands.py) | `atr_tail_bands_tail` | Tail |
| 59 | 109891 | [aura_squeeze](../../bamboo_ta/pine_studies/aura_squeeze.py) | `aura_squeeze_basis` | Trend Midline |
| 60 | 99104 | [dual_center_squeeze](../../bamboo_ta/pine_studies/dual_center_squeeze.py) | `dual_center_squeeze_squeeze` | BB-Kelt Squeeze |
| 61 | 4640 | [jxmodi_cross](../../bamboo_ta/pine_studies/jxmodi_cross.py) | `jxmodi_strength` | plot_16 |
| 62 | 2474 | [gedhusek_trend_fibonacci](../../bamboo_ta/pine_studies/gedhusek_trend_fibonacci.py) | `gedhusek_trend_fibonacci_lower` | lowerFib |
| 63 | 99023 | [buy_hold_entry_filter](../../bamboo_ta/pine_studies/buy_hold_entry_filter.py) | `buy_hold_entry_filter_basis` | value_14_0 |
| 64 | 4771 | [fibonacci_ghost_cloud](../../bamboo_ta/pine_studies/fibonacci_ghost_cloud.py) | `fibonacci_ghost_cloud_upper` | plot_390 |
| 65 | 109965 | [tema_wma_retest](../../bamboo_ta/pine_studies/tema_wma_retest.py) | `tema_wma_retest_tema` | TEMA |
| 66 | 2722 | [donchian_extreme_age](../../bamboo_ta/pine_studies/donchian_extreme_age.py) | `donchian_extreme_age_middle` | Mean |
| 67 | 121974 | [aura_volume_delta](../../bamboo_ta/pine_studies/aura_volume_delta.py) | `aura_volume_delta_flow` | Aura Delta |
| 68 | 87309 | [full_candle_ema_cross](../../bamboo_ta/pine_studies/full_candle_ema_cross.py) | `full_ema_basis` | 9 EMA |
| 69 | 79977 | [luminous_volume_flow](../../bamboo_ta/pine_studies/luminous_volume_flow.py) | `luminous_volume_flow_flow` | Volume Flow |
| 70 | 81107 | [progo](../../bamboo_ta/pine_studies/progo.py) | `progo_intrabar` | plot_11 |
| 71 | 89396 | [gamma_inspired_walls](../../bamboo_ta/pine_studies/gamma_inspired_walls.py) | `gamma_inspired_walls_center` | Dynamic Zero Gamma Pivot |
| 72 | 2708 | [paired_support_bands](../../bamboo_ta/pine_studies/paired_support_bands.py) | `paired_support_bands_quick` | EMA8 |
| 73 | 80221 | [matp_rsi_position](../../bamboo_ta/pine_studies/matp_rsi_position.py) | `matp_rsi_position_quick` | f_sma |
| 74 | 104656 | [tma_residual_bands](../../bamboo_ta/pine_studies/tma_residual_bands.py) | `tma_residual_bands_center` | TMA |
| 75 | 121126 | [last_extreme_bodies](../../bamboo_ta/pine_studies/last_extreme_bodies.py) | `last_extreme_bodies_peak` | HH |
| 76 | 81626 | [inside_pin_bar](../../bamboo_ta/pine_studies/inside_pin_bar.py) | `inside_pin_bar_both` | Inside Pin Bar |
| 77 | 1207 | [webby_year_distance](../../bamboo_ta/pine_studies/webby_year_distance.py) | `webby_year_distance_display` | % Off High |
| 78 | 84067 | [vpe_volume_patterns](../../bamboo_ta/pine_studies/vpe_volume_patterns.py) | `vpe_volume_patterns_doji` | Doji |
| 79 | 120075 | [volatility_guppy](../../bamboo_ta/pine_studies/volatility_guppy.py) | `volatility_guppy_unit` | unit |
| 80 | 103002 | [dema_rsi](../../bamboo_ta/pine_studies/dema_rsi.py) | `dema_rsi_strength` | M |
| 81 | 3603 | [harkat_momentum](../../bamboo_ta/pine_studies/harkat_momentum.py) | `harkat_momentum_score` | h |
| 82 | 82498 | [aegis_power_candles](../../bamboo_ta/pine_studies/aegis_power_candles.py) | `aegis_power_candles_upper` | Upper Volatility Band |
| 83 | 121266 | [doda_stochastic](../../bamboo_ta/pine_studies/doda_stochastic.py) | `doda_stochastic_line` | Doda |
| 84 | 94359 | [price_movement_factor](../../bamboo_ta/pine_studies/price_movement_factor.py) | `price_movement_factor_line` | Pricemovement indicator (PMI) |
| 85 | 90089 | [high_low_poc](../../bamboo_ta/pine_studies/high_low_poc.py) | `high_low_poc_middle` | POC |
| 86 | 3238 | [saint_stochastic_alerts](../../bamboo_ta/pine_studies/saint_stochastic_alerts.py) | `saint_stochastic_alerts_quick` | %K |
| 87 | 87087 | [bandwidth_expansion_state](../../bamboo_ta/pine_studies/bandwidth_expansion_state.py) | `bandwidth_expansion_state_width` | BBW |
| 88 | 5353 | [average_proportional_capital](../../bamboo_ta/pine_studies/average_proportional_capital.py) | `average_proportional_capital_flow` | CPM |
| 89 | 86098 | [taylor_high_volume_filter](../../bamboo_ta/pine_studies/taylor_high_volume_filter.py) | `taylor_high_volume_filter_filtered` | Volume Filter |
| 90 | 1194 | [webby_tightness](../../bamboo_ta/pine_studies/webby_tightness.py) | `webby_tightness_score` | Ratio |
| 91 | 106522 | [wick_body_averages](../../bamboo_ta/pine_studies/wick_body_averages.py) | `wick_body_averages_body_mean` | plot_16 |
| 92 | 3194 | [price_weighted_volume_ribbon](../../bamboo_ta/pine_studies/price_weighted_volume_ribbon.py) | `price_weighted_volume_ribbon_value` | PWV |
| 93 | 3262 | [hhv_llv_trend](../../bamboo_ta/pine_studies/hhv_llv_trend.py) | `hhv_llv_trend_upper` | HHV3 |
| 94 | 134918 | [ema_deviation_breaks](../../bamboo_ta/pine_studies/ema_deviation_breaks.py) | `ema_deviation_breaks_line` | Moving Average |
| 95 | 82053 | [coefficient_variation_bands](../../bamboo_ta/pine_studies/coefficient_variation_bands.py) | `coefficient_variation_bands_upper` | Upper Band |
| 96 | 105772 | [stochastic_rmi](../../bamboo_ta/pine_studies/stochastic_rmi.py) | `stochastic_rmi_quick` | K |
| 97 | 84197 | [price_oscillator_tr](../../bamboo_ta/pine_studies/price_oscillator_tr.py) | `price_oscillator_tr_line` | Price Oscillator |
| 98 | 109427 | [historical_volatility_stochastic](../../bamboo_ta/pine_studies/historical_volatility_stochastic.py) | `historical_volatility_stochastic_quick` | %D Fast |
| 99 | 108523 | [candle_scale_comparison](../../bamboo_ta/pine_studies/candle_scale_comparison.py) | `candle_scale_comparison_buyers` | Avg Bullish Scale |
| 100 | 110187 | [normalized_momentum](../../bamboo_ta/pine_studies/normalized_momentum.py) | `normalized_momentum_quick` | Normalized Momentum |
