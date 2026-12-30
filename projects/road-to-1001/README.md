# Bamboo TA — The Road to 1001

The public count combines 589 existing names, including existing aliases,
with 280 new candle functions and 132 standalone research calculations.
Research tools use a separate namespace so a future trade outcome cannot
accidentally be broadcast to every candle in a feature pipeline.

| Expansion | Scope | Functions |
| --- | --- | ---: |
| 009 | Numerical Pine studies, excluding presentation and order execution | 100 |
| 010 | Regime, robust statistics and volatility | 36 |
| 011 | Trend models, causal filters and information theory | 36 |
| 012 | Momentum, reversion and market structure | 36 |
| 013 | Sessions, liquidity and volume profiles | 36 |
| 014 | Dependence, pairs and breadth | 36 |
| 015 | Return risk, drawdowns and sizing | 36 |
| 016 | Signal processing, data quality and aggregation | 36 |
| 017 | Execution costs, backtest audits and trade outcomes | 36 |
| 018 | Evaluation and portfolio analysis | 24 |

## Choosing an interface

A causal indicator takes aligned Series or price panels. Use the full
[function catalog](../../documentation/indicators.md) for formulas,
defaults, first usable observations and parameterized examples. Cross-market
inputs must be known by the decision time. Align by availability, avoid
backfilling and supply the actual historical constituents of a universe.

```python
import bamboo_ta as bta

# df has aligned close and benchmark columns ordered by availability.
beta = bta.rolling_beta(df.close, df.benchmark, length=30)
other = df.bta.rolling_beta(benchmark=df.benchmark, length=30)
pipeline = bta.IndicatorPipeline(lookahead=False)
pipeline.add("rolling_beta", benchmark=df.benchmark, length=30, alias="beta")
features = pipeline.run(df.copy(), show_progress=False)
assert beta.equals(other) and beta.equals(pipeline.get_result("beta"))
```

A research result may be a scalar, a portfolio matrix, or a list of folds.
The [research guide](../../documentation/research.md) has independent
examples. Preserve the distinction between observations, estimates and
executed fills. Candle-only liquidity metrics are proxies. Use closed trades
for performance reporting. Final-sample statistics cannot be used to select
earlier entries. Neither a statistical score nor a successful calculation
test establishes investment performance.

## Validation scope

All 100 Pine profiles and 49 analytical studies passed the cumulative V3 gate
with a default and a second configuration. The Pine cases use 1,300 synthetic
bars. The additional analytical engine tests use 1,499 closed daily BTC bars.
These are local calculation studies. No native TradingView export or strategy
replay certification is implied. See the [Pine study notes](../pine-script-indicator-expansion-009/README.md)
for the differences from the raw converter and the specific outputs checked.

The analytical engine review covered 144,842 finite observations per method.
The mathematical references for `ou_equilibrium_distance` and `ou_half_life`
used the agreed signed four-decimal truncation rule 22 times near unit roots.
The PineTS comparisons for these analytical cases needed no such allowance.
The remaining 131 analytical functions have independent formula checks and
causality tests. They have no external-engine rating. The 132 research tools
use domain checks and two deterministic examples per tool across three call
routes. They do not inherit an indicator validation level.

For session calculations use ordered timestamps in the intended trading
timezone. Supply a sorted DatetimeIndex even when some candles are missing.
Passing a market panel on a different index to an accessor or pipeline raises
an error. A passing index check cannot establish when an external data source
actually published a value.

## Review workflow

1. Confirm the selected archive revisions and [hashes](../pine-script-indicator-expansion-009/sources.json).
   Check defaults, alternate settings and observed signals. Validate the
   selected numerical studies in isolation with the local PineTS engine.
2. Run independent mathematics, index, input mutation and truncated-history tests.
   Check the [validation levels](../../documentation/validation_levels.md)
   separately for each configuration. Preserve exact event alignment.
3. Exercise the entire registry, including existing utilities, and run the
   selective release preview. Review inputs and outputs before accepting new
   reference data. Preserve all old reference records.

```bash
python tools/road_pine_validate.py --archive "$ARCHIVE"
python tools/road_analytics_validate.py
python -m pytest -q tests/test_road_*.py
python tools/indicator_baselines.py compare
python tools/research_baselines.py
python tools/research_guide.py --check
python tools/test_all_indicators.py
python -m pytest -q
python tools/prepare_main.py --check
```

For a research correction, generate a candidate with
`python tools/research_baselines.py --review "$review/research.json.gz"`
outside the checkout. Compare inputs, signatures and outputs for each case
against independent calculations. Use `--write-hashes` and `--check-hashes`
with a temporary path for same-environment regression checks.

## Family index

The 25 priority studies appear in bold. A dagger (†) identifies a study with
an additional PineTS check in `tools/road_analytics_validate.py`. Each check
applies only to its tested inputs and settings. The analytical reference suite
uses independent numerical benchmarks, including single-window comparisons.
See the [Pine scope](../pine-script-indicator-expansion-009/README.md) for
the chart calculations and exclusions.

### 010 · Market regimes

- **[`rolling_hurst_rs`](../../bamboo_ta/analytics/rolling_hurst_rs.py)**
- **[`detrended_fluctuation_exponent`](../../bamboo_ta/analytics/detrended_fluctuation_exponent.py)**
- **[`variance_ratio_test`](../../bamboo_ta/analytics/variance_ratio_test.py)** †
- [`runs_test_zscore`](../../bamboo_ta/analytics/runs_test_zscore.py) †
- [`sign_persistence`](../../bamboo_ta/analytics/sign_persistence.py) †
- [`transition_probabilities`](../../bamboo_ta/analytics/transition_probabilities.py) †
- [`regime_dwell_time`](../../bamboo_ta/analytics/regime_dwell_time.py)
- [`page_hinkley_change`](../../bamboo_ta/analytics/page_hinkley_change.py)
- **[`cusum_breaks`](../../bamboo_ta/analytics/cusum_breaks.py)**
- **[`bayesian_change_probability`](../../bamboo_ta/analytics/bayesian_change_probability.py)**
- [`directional_change_events`](../../bamboo_ta/analytics/directional_change_events.py)
- [`time_under_trend`](../../bamboo_ta/analytics/time_under_trend.py)

### 010 · Robust statistics

- [`median_absolute_deviation`](../../bamboo_ta/analytics/median_absolute_deviation.py)
- [`robust_zscore`](../../bamboo_ta/analytics/robust_zscore.py)
- [`hampel_filter`](../../bamboo_ta/analytics/hampel_filter.py)
- [`winsorized_mean`](../../bamboo_ta/analytics/winsorized_mean.py)
- [`trimmed_mean`](../../bamboo_ta/analytics/trimmed_mean.py)
- [`interquartile_range`](../../bamboo_ta/analytics/interquartile_range.py)
- [`bowley_skewness`](../../bamboo_ta/analytics/bowley_skewness.py)
- [`medcouple`](../../bamboo_ta/analytics/medcouple.py)
- [`biweight_midvariance`](../../bamboo_ta/analytics/biweight_midvariance.py)
- [`qn_scale`](../../bamboo_ta/analytics/qn_scale.py)
- [`rolling_mode`](../../bamboo_ta/analytics/rolling_mode.py)
- [`percentile_rank`](../../bamboo_ta/analytics/percentile_rank.py) †

### 010 · Volatility

- **[`rogers_satchell_volatility`](../../bamboo_ta/analytics/rogers_satchell_volatility.py)** †
- [`garman_klass_volatility`](../../bamboo_ta/analytics/garman_klass_volatility.py) †
- [`yang_zhang_volatility`](../../bamboo_ta/analytics/yang_zhang_volatility.py) †
- **[`realized_bipower_variation`](../../bamboo_ta/analytics/realized_bipower_variation.py)** †
- **[`jump_variation`](../../bamboo_ta/analytics/jump_variation.py)** †
- [`realized_quarticity`](../../bamboo_ta/analytics/realized_quarticity.py) †
- [`upside_semivariance`](../../bamboo_ta/analytics/upside_semivariance.py) †
- [`downside_semivariance`](../../bamboo_ta/analytics/downside_semivariance.py) †
- **[`volatility_of_volatility`](../../bamboo_ta/analytics/volatility_of_volatility.py)**
- [`ewma_variance`](../../bamboo_ta/analytics/ewma_variance.py)
- [`har_volatility_forecast`](../../bamboo_ta/analytics/har_volatility_forecast.py) †
- [`volatility_term_slope`](../../bamboo_ta/analytics/volatility_term_slope.py)

### 011 · Trend estimation

- **[`theil_sen_slope`](../../bamboo_ta/analytics/theil_sen_slope.py)**
- [`siegel_repeated_median`](../../bamboo_ta/analytics/siegel_repeated_median.py)
- [`huber_trend`](../../bamboo_ta/analytics/huber_trend.py)
- [`quantile_regression_channel`](../../bamboo_ta/analytics/quantile_regression_channel.py)
- [`rolling_log_trend`](../../bamboo_ta/analytics/rolling_log_trend.py) †
- [`regression_prediction_interval`](../../bamboo_ta/analytics/regression_prediction_interval.py)
- **[`mann_kendall_trend`](../../bamboo_ta/analytics/mann_kendall_trend.py)** †
- [`regression_residual_zscore`](../../bamboo_ta/analytics/regression_residual_zscore.py) †
- [`rolling_slope_tstat`](../../bamboo_ta/analytics/rolling_slope_tstat.py) †
- [`segmented_trend_break`](../../bamboo_ta/analytics/segmented_trend_break.py)
- [`rolling_curvature`](../../bamboo_ta/analytics/rolling_curvature.py) †
- [`trend_line_violations`](../../bamboo_ta/analytics/trend_line_violations.py)

### 011 · Causal filters

- [`kalman_local_level`](../../bamboo_ta/analytics/kalman_local_level.py)
- **[`kalman_local_trend`](../../bamboo_ta/analytics/kalman_local_trend.py)**
- [`alpha_beta_filter`](../../bamboo_ta/analytics/alpha_beta_filter.py)
- [`holt_linear_smoothing`](../../bamboo_ta/analytics/holt_linear_smoothing.py)
- [`one_euro_filter`](../../bamboo_ta/analytics/one_euro_filter.py)
- [`trailing_savitzky_golay`](../../bamboo_ta/analytics/trailing_savitzky_golay.py)
- [`gaussian_causal_filter`](../../bamboo_ta/analytics/gaussian_causal_filter.py) †
- [`ehlers_roofing_filter`](../../bamboo_ta/analytics/ehlers_roofing_filter.py)
- [`butterworth_lowpass`](../../bamboo_ta/analytics/butterworth_lowpass.py)
- [`chebyshev_lowpass`](../../bamboo_ta/analytics/chebyshev_lowpass.py)
- [`causal_wiener_filter`](../../bamboo_ta/analytics/causal_wiener_filter.py)
- [`median_hybrid_filter`](../../bamboo_ta/analytics/median_hybrid_filter.py)

### 011 · Cycles and information

- **[`spectral_entropy`](../../bamboo_ta/analytics/spectral_entropy.py)**
- [`spectral_centroid`](../../bamboo_ta/analytics/spectral_centroid.py)
- **[`dominant_fft_period`](../../bamboo_ta/analytics/dominant_fft_period.py)**
- [`lomb_scargle_period`](../../bamboo_ta/analytics/lomb_scargle_period.py)
- **[`autocorrelation_periodogram`](../../bamboo_ta/analytics/autocorrelation_periodogram.py)**
- **[`wavelet_band_energy`](../../bamboo_ta/analytics/wavelet_band_energy.py)**
- **[`permutation_entropy`](../../bamboo_ta/analytics/permutation_entropy.py)**
- [`sample_entropy`](../../bamboo_ta/analytics/sample_entropy.py)
- [`approximate_entropy`](../../bamboo_ta/analytics/approximate_entropy.py)
- [`lempel_ziv_complexity`](../../bamboo_ta/analytics/lempel_ziv_complexity.py)
- [`mutual_information`](../../bamboo_ta/analytics/mutual_information.py)
- [`partial_autocorrelation`](../../bamboo_ta/analytics/partial_autocorrelation.py)

### 012 · Momentum and reversal

- [`skip_period_momentum`](../../bamboo_ta/analytics/skip_period_momentum.py) †
- [`risk_adjusted_momentum`](../../bamboo_ta/analytics/risk_adjusted_momentum.py) †
- [`residual_momentum`](../../bamboo_ta/analytics/residual_momentum.py)
- [`path_consistency`](../../bamboo_ta/analytics/path_consistency.py) †
- [`frog_in_pan_momentum`](../../bamboo_ta/analytics/frog_in_pan_momentum.py) †
- [`return_reversal_score`](../../bamboo_ta/analytics/return_reversal_score.py) †
- [`momentum_half_life`](../../bamboo_ta/analytics/momentum_half_life.py)
- [`up_down_capture_momentum`](../../bamboo_ta/analytics/up_down_capture_momentum.py)
- [`momentum_breadth_by_horizon`](../../bamboo_ta/analytics/momentum_breadth_by_horizon.py) †
- [`return_acceleration_zscore`](../../bamboo_ta/analytics/return_acceleration_zscore.py)
- [`record_high_intensity`](../../bamboo_ta/analytics/record_high_intensity.py)
- [`momentum_turnover`](../../bamboo_ta/analytics/momentum_turnover.py) †

### 012 · Reversion

- **[`ou_half_life`](../../bamboo_ta/analytics/ou_half_life.py)** †
- [`ou_equilibrium_distance`](../../bamboo_ta/analytics/ou_equilibrium_distance.py) †
- **[`rolling_ar1_coefficient`](../../bamboo_ta/analytics/rolling_ar1_coefficient.py)** †
- [`mean_crossing_rate`](../../bamboo_ta/analytics/mean_crossing_rate.py)
- [`excursion_duration`](../../bamboo_ta/analytics/excursion_duration.py)
- [`excursion_area`](../../bamboo_ta/analytics/excursion_area.py)
- [`reversion_hit_rate`](../../bamboo_ta/analytics/reversion_hit_rate.py)
- [`reversion_speed`](../../bamboo_ta/analytics/reversion_speed.py)
- [`band_occupancy`](../../bamboo_ta/analytics/band_occupancy.py)
- [`band_reentry_delay`](../../bamboo_ta/analytics/band_reentry_delay.py)
- [`deviation_asymmetry`](../../bamboo_ta/analytics/deviation_asymmetry.py)
- [`stationary_spread_test`](../../bamboo_ta/analytics/stationary_spread_test.py) †

### 012 · Price structure

- [`directional_change_overshoot`](../../bamboo_ta/analytics/directional_change_overshoot.py)
- [`swing_leg_duration`](../../bamboo_ta/analytics/swing_leg_duration.py)
- [`swing_retracement_depth`](../../bamboo_ta/analytics/swing_retracement_depth.py)
- [`swing_extension_ratio`](../../bamboo_ta/analytics/swing_extension_ratio.py)
- [`support_touch_count`](../../bamboo_ta/analytics/support_touch_count.py) †
- [`level_retest_latency`](../../bamboo_ta/analytics/level_retest_latency.py)
- [`breakout_acceptance`](../../bamboo_ta/analytics/breakout_acceptance.py)
- **[`false_breakout_rate`](../../bamboo_ta/analytics/false_breakout_rate.py)**
- [`range_rotation_factor`](../../bamboo_ta/analytics/range_rotation_factor.py) †
- [`price_level_age`](../../bamboo_ta/analytics/price_level_age.py) †
- [`congestion_density`](../../bamboo_ta/analytics/congestion_density.py) †
- [`price_discovery_ratio`](../../bamboo_ta/analytics/price_discovery_ratio.py) †

### 013 · Trading sessions

- [`opening_range`](../../bamboo_ta/analytics/opening_range.py)
- [`previous_session_levels`](../../bamboo_ta/analytics/previous_session_levels.py)
- [`session_return`](../../bamboo_ta/analytics/session_return.py)
- [`overnight_return`](../../bamboo_ta/analytics/overnight_return.py)
- [`session_gap_fill`](../../bamboo_ta/analytics/session_gap_fill.py)
- [`session_range_percentile`](../../bamboo_ta/analytics/session_range_percentile.py)
- [`session_volume_curve`](../../bamboo_ta/analytics/session_volume_curve.py)
- [`intraday_seasonality`](../../bamboo_ta/analytics/intraday_seasonality.py)
- [`weekday_return_profile`](../../bamboo_ta/analytics/weekday_return_profile.py)
- [`hour_of_week_volatility`](../../bamboo_ta/analytics/hour_of_week_volatility.py)
- [`session_close_location`](../../bamboo_ta/analytics/session_close_location.py)
- [`time_to_session_extreme`](../../bamboo_ta/analytics/time_to_session_extreme.py)

### 013 · Volume and liquidity

- **[`amihud_illiquidity`](../../bamboo_ta/analytics/amihud_illiquidity.py)** †
- [`roll_spread_estimate`](../../bamboo_ta/analytics/roll_spread_estimate.py) †
- **[`corwin_schultz_spread`](../../bamboo_ta/analytics/corwin_schultz_spread.py)**
- [`high_low_liquidity_ratio`](../../bamboo_ta/analytics/high_low_liquidity_ratio.py) †
- [`zero_return_fraction`](../../bamboo_ta/analytics/zero_return_fraction.py) †
- [`kyle_lambda_proxy`](../../bamboo_ta/analytics/kyle_lambda_proxy.py) †
- [`volume_concentration`](../../bamboo_ta/analytics/volume_concentration.py) †
- [`dollar_volume_shock`](../../bamboo_ta/analytics/dollar_volume_shock.py)
- [`turnover_velocity`](../../bamboo_ta/analytics/turnover_velocity.py) †
- [`volume_autocorrelation`](../../bamboo_ta/analytics/volume_autocorrelation.py) †
- [`volume_return_lead_lag`](../../bamboo_ta/analytics/volume_return_lead_lag.py)
- [`volume_clock_speed`](../../bamboo_ta/analytics/volume_clock_speed.py) †

### 013 · VWAP and price distribution

- **[`event_anchored_vwap`](../../bamboo_ta/analytics/event_anchored_vwap.py)** †
- [`vwap_distance_in_atr`](../../bamboo_ta/analytics/vwap_distance_in_atr.py) †
- [`vwap_crossing_frequency`](../../bamboo_ta/analytics/vwap_crossing_frequency.py)
- [`vwap_drift`](../../bamboo_ta/analytics/vwap_drift.py) †
- [`vwap_volume_quantiles`](../../bamboo_ta/analytics/vwap_volume_quantiles.py)
- [`value_area_levels`](../../bamboo_ta/analytics/value_area_levels.py)
- [`point_of_control_shift`](../../bamboo_ta/analytics/point_of_control_shift.py)
- [`profile_entropy`](../../bamboo_ta/analytics/profile_entropy.py)
- [`high_volume_nodes`](../../bamboo_ta/analytics/high_volume_nodes.py)
- [`low_volume_nodes`](../../bamboo_ta/analytics/low_volume_nodes.py)
- [`volume_at_cost_skew`](../../bamboo_ta/analytics/volume_at_cost_skew.py) †
- [`profile_overlap`](../../bamboo_ta/analytics/profile_overlap.py)

### 014 · Market dependence

- [`rolling_pearson`](../../bamboo_ta/analytics/rolling_pearson.py)
- [`rolling_spearman`](../../bamboo_ta/analytics/rolling_spearman.py)
- [`rolling_kendall`](../../bamboo_ta/analytics/rolling_kendall.py)
- [`rolling_beta`](../../bamboo_ta/analytics/rolling_beta.py)
- [`downside_beta`](../../bamboo_ta/analytics/downside_beta.py)
- [`upside_beta`](../../bamboo_ta/analytics/upside_beta.py)
- [`rolling_alpha`](../../bamboo_ta/analytics/rolling_alpha.py)
- [`tracking_error`](../../bamboo_ta/analytics/tracking_error.py)
- [`information_ratio`](../../bamboo_ta/analytics/information_ratio.py)
- [`lead_lag_correlation`](../../bamboo_ta/analytics/lead_lag_correlation.py)
- **[`tail_dependence`](../../bamboo_ta/analytics/tail_dependence.py)**
- [`rolling_cosine_similarity`](../../bamboo_ta/analytics/rolling_cosine_similarity.py)

### 014 · Pairs and spreads

- [`price_ratio_spread`](../../bamboo_ta/analytics/price_ratio_spread.py)
- [`log_price_spread`](../../bamboo_ta/analytics/log_price_spread.py)
- **[`rolling_hedge_ratio`](../../bamboo_ta/analytics/rolling_hedge_ratio.py)**
- [`kalman_hedge_ratio`](../../bamboo_ta/analytics/kalman_hedge_ratio.py)
- [`hedged_spread_zscore`](../../bamboo_ta/analytics/hedged_spread_zscore.py)
- [`engle_granger_test`](../../bamboo_ta/analytics/engle_granger_test.py)
- [`spread_crossing_frequency`](../../bamboo_ta/analytics/spread_crossing_frequency.py)
- [`spread_holding_time`](../../bamboo_ta/analytics/spread_holding_time.py)
- [`spread_divergence_events`](../../bamboo_ta/analytics/spread_divergence_events.py)
- [`hedge_ratio_instability`](../../bamboo_ta/analytics/hedge_ratio_instability.py)
- [`relative_strength_line`](../../bamboo_ta/analytics/relative_strength_line.py)
- [`rolling_cointegration_residual`](../../bamboo_ta/analytics/rolling_cointegration_residual.py)

### 014 · Market breadth

- [`advance_decline_line`](../../bamboo_ta/analytics/advance_decline_line.py)
- [`mcclellan_oscillator`](../../bamboo_ta/analytics/mcclellan_oscillator.py)
- [`mcclellan_summation_index`](../../bamboo_ta/analytics/mcclellan_summation_index.py)
- [`arms_index`](../../bamboo_ta/analytics/arms_index.py)
- [`new_high_low_index`](../../bamboo_ta/analytics/new_high_low_index.py)
- [`percent_above_average`](../../bamboo_ta/analytics/percent_above_average.py)
- [`breadth_thrust`](../../bamboo_ta/analytics/breadth_thrust.py)
- [`absolute_breadth_index`](../../bamboo_ta/analytics/absolute_breadth_index.py)
- [`cross_sectional_dispersion`](../../bamboo_ta/analytics/cross_sectional_dispersion.py)
- [`equal_weight_return`](../../bamboo_ta/analytics/equal_weight_return.py)
- [`breadth_divergence`](../../bamboo_ta/analytics/breadth_divergence.py)
- [`median_constituent_return`](../../bamboo_ta/analytics/median_constituent_return.py)

### 015 · Return risk

- [`historical_var`](../../documentation/research.md#historical_var)
- [`expected_shortfall`](../../documentation/research.md#expected_shortfall)
- [`parametric_var`](../../documentation/research.md#parametric_var)
- [`cornish_fisher_var`](../../documentation/research.md#cornish_fisher_var)
- [`lower_partial_moment`](../../documentation/research.md#lower_partial_moment)
- [`omega_ratio`](../../documentation/research.md#omega_ratio)
- [`calmar_ratio`](../../documentation/research.md#calmar_ratio)
- [`gain_to_pain_ratio`](../../documentation/research.md#gain_to_pain_ratio)
- [`tail_ratio`](../../documentation/research.md#tail_ratio)
- [`kappa_three`](../../documentation/research.md#kappa_three)
- [`martin_ratio`](../../documentation/research.md#martin_ratio)
- [`pain_ratio`](../../documentation/research.md#pain_ratio)

### 015 · Drawdowns

- [`underwater_duration`](../../documentation/research.md#underwater_duration)
- [`drawdown_episodes`](../../documentation/research.md#drawdown_episodes)
- [`time_to_recovery`](../../documentation/research.md#time_to_recovery)
- [`conditional_drawdown_at_risk`](../../documentation/research.md#conditional_drawdown_at_risk)
- [`pain_index`](../../documentation/research.md#pain_index)
- [`recovery_factor`](../../documentation/research.md#recovery_factor)
- [`drawdown_frequency`](../../documentation/research.md#drawdown_frequency)
- [`rolling_max_drawdown`](../../documentation/research.md#rolling_max_drawdown)
- [`drawup`](../../documentation/research.md#drawup)
- [`drawdown_area`](../../documentation/research.md#drawdown_area)
- [`average_drawdown_depth`](../../documentation/research.md#average_drawdown_depth)
- [`longest_loss_streak`](../../documentation/research.md#longest_loss_streak)

### 015 · Position sizing

- [`fixed_fractional_size`](../../documentation/research.md#fixed_fractional_size)
- [`volatility_target_size`](../../documentation/research.md#volatility_target_size)
- [`atr_risk_size`](../../documentation/research.md#atr_risk_size)
- [`fractional_kelly_size`](../../documentation/research.md#fractional_kelly_size)
- [`risk_of_ruin_estimate`](../../documentation/research.md#risk_of_ruin_estimate)
- [`portfolio_heat`](../../documentation/research.md#portfolio_heat)
- [`leverage_cap`](../../documentation/research.md#leverage_cap)
- [`margin_utilization`](../../documentation/research.md#margin_utilization)
- [`liquidation_distance`](../../documentation/research.md#liquidation_distance)
- [`contract_notional`](../../documentation/research.md#contract_notional)
- [`tick_value`](../../documentation/research.md#tick_value)
- [`position_rounding`](../../documentation/research.md#position_rounding)

### 016 · Signal processing

- [`bars_since_event`](../../documentation/research.md#bars_since_event)
- [`value_when_event`](../../documentation/research.md#value_when_event)
- [`event_debounce`](../../documentation/research.md#event_debounce)
- [`signal_cooldown`](../../documentation/research.md#signal_cooldown)
- [`hysteresis_state`](../../documentation/research.md#hysteresis_state)
- [`signal_persistence`](../../documentation/research.md#signal_persistence)
- [`signal_expiry`](../../documentation/research.md#signal_expiry)
- [`alternating_events`](../../documentation/research.md#alternating_events)
- [`sequence_within_bars`](../../documentation/research.md#sequence_within_bars)
- [`event_confluence`](../../documentation/research.md#event_confluence)
- [`resolve_signal_conflicts`](../../documentation/research.md#resolve_signal_conflicts)
- [`signal_to_position`](../../documentation/research.md#signal_to_position)

### 016 · Candle quality

- [`ohlcv_integrity`](../../documentation/research.md#ohlcv_integrity)
- [`missing_candle_intervals`](../../documentation/research.md#missing_candle_intervals)
- [`duplicate_bar_conflicts`](../../documentation/research.md#duplicate_bar_conflicts)
- [`stale_price_runs`](../../documentation/research.md#stale_price_runs)
- [`timestamp_jitter`](../../documentation/research.md#timestamp_jitter)
- [`incomplete_candle_mask`](../../documentation/research.md#incomplete_candle_mask)
- [`price_tick_violations`](../../documentation/research.md#price_tick_violations)
- [`volume_unit_check`](../../documentation/research.md#volume_unit_check)
- [`extreme_return_flags`](../../documentation/research.md#extreme_return_flags)
- [`session_coverage`](../../documentation/research.md#session_coverage)
- [`data_freshness`](../../documentation/research.md#data_freshness)
- [`candle_revision_diff`](../../documentation/research.md#candle_revision_diff)

### 016 · Aggregation

- [`resample_closed_ohlcv`](../../documentation/research.md#resample_closed_ohlcv)
- [`align_asof_closed`](../../documentation/research.md#align_asof_closed)
- [`higher_timeframe_availability`](../../documentation/research.md#higher_timeframe_availability)
- [`rolling_time_window`](../../documentation/research.md#rolling_time_window)
- [`volume_bars`](../../documentation/research.md#volume_bars)
- [`dollar_bars`](../../documentation/research.md#dollar_bars)
- [`range_bars`](../../documentation/research.md#range_bars)
- [`tick_imbalance_bars`](../../documentation/research.md#tick_imbalance_bars)
- [`volume_imbalance_bars`](../../documentation/research.md#volume_imbalance_bars)
- [`trading_calendar_mask`](../../documentation/research.md#trading_calendar_mask)
- [`session_boundary_flags`](../../documentation/research.md#session_boundary_flags)
- [`bar_completion_ratio`](../../documentation/research.md#bar_completion_ratio)

### 017 · Execution costs

- [`fee_ledger`](../../documentation/research.md#fee_ledger)
- [`funding_accrual`](../../documentation/research.md#funding_accrual)
- [`borrow_cost`](../../documentation/research.md#borrow_cost)
- [`execution_shortfall`](../../documentation/research.md#execution_shortfall)
- [`spread_cost`](../../documentation/research.md#spread_cost)
- [`square_root_impact`](../../documentation/research.md#square_root_impact)
- [`participation_rate`](../../documentation/research.md#participation_rate)
- [`break_even_move`](../../documentation/research.md#break_even_move)
- [`turnover_cost`](../../documentation/research.md#turnover_cost)
- [`capacity_estimate`](../../documentation/research.md#capacity_estimate)
- [`fill_ratio`](../../documentation/research.md#fill_ratio)
- [`queue_wait_time`](../../documentation/research.md#queue_wait_time)

### 017 · Backtest audits

- [`prefix_invariance`](../../documentation/research.md#prefix_invariance)
- [`future_perturbation_check`](../../documentation/research.md#future_perturbation_check)
- [`warmup_convergence`](../../documentation/research.md#warmup_convergence)
- [`signal_availability_audit`](../../documentation/research.md#signal_availability_audit)
- [`index_alignment_report`](../../documentation/research.md#index_alignment_report)
- [`indicator_cache_key`](../../documentation/research.md#indicator_cache_key)
- [`signal_replay_diff`](../../documentation/research.md#signal_replay_diff)
- [`stale_feature_mask`](../../documentation/research.md#stale_feature_mask)
- [`candle_confirmation_delay`](../../documentation/research.md#candle_confirmation_delay)
- [`same_bar_order_ambiguity`](../../documentation/research.md#same_bar_order_ambiguity)
- [`parameter_alias_audit`](../../documentation/research.md#parameter_alias_audit)
- [`pipeline_dependency_check`](../../documentation/research.md#pipeline_dependency_check)

### 017 · Trade analysis

- [`trade_expectancy`](../../documentation/research.md#trade_expectancy)
- [`profit_factor`](../../documentation/research.md#profit_factor)
- [`payoff_ratio`](../../documentation/research.md#payoff_ratio)
- [`trade_win_rate`](../../documentation/research.md#trade_win_rate)
- [`maximum_adverse_excursion`](../../documentation/research.md#maximum_adverse_excursion)
- [`maximum_favorable_excursion`](../../documentation/research.md#maximum_favorable_excursion)
- [`trade_capture_ratio`](../../documentation/research.md#trade_capture_ratio)
- [`trade_duration_summary`](../../documentation/research.md#trade_duration_summary)
- [`r_multiple_distribution`](../../documentation/research.md#r_multiple_distribution)
- [`consecutive_trade_runs`](../../documentation/research.md#consecutive_trade_runs)
- [`exposure_time`](../../documentation/research.md#exposure_time)
- [`trade_cost_attribution`](../../documentation/research.md#trade_cost_attribution)

### 018 · Model evaluation

- [`purged_time_split`](../../documentation/research.md#purged_time_split)
- [`embargo_mask`](../../documentation/research.md#embargo_mask)
- [`walk_forward_windows`](../../documentation/research.md#walk_forward_windows)
- [`block_bootstrap_indices`](../../documentation/research.md#block_bootstrap_indices)
- [`bootstrap_metric_interval`](../../documentation/research.md#bootstrap_metric_interval)
- [`deflated_sharpe`](../../documentation/research.md#deflated_sharpe)
- [`probabilistic_sharpe`](../../documentation/research.md#probabilistic_sharpe)
- [`backtest_overfitting_probability`](../../documentation/research.md#backtest_overfitting_probability)
- [`multiple_testing_fdr`](../../documentation/research.md#multiple_testing_fdr)
- [`parameter_stability_map`](../../documentation/research.md#parameter_stability_map)
- [`out_of_sample_decay`](../../documentation/research.md#out_of_sample_decay)
- [`minimum_track_record_length`](../../documentation/research.md#minimum_track_record_length)

### 018 · Portfolio analysis

- [`rolling_covariance`](../../documentation/research.md#rolling_covariance)
- [`shrinkage_covariance`](../../documentation/research.md#shrinkage_covariance)
- [`marginal_risk_contribution`](../../documentation/research.md#marginal_risk_contribution)
- [`equal_risk_weights`](../../documentation/research.md#equal_risk_weights)
- [`inverse_volatility_weights`](../../documentation/research.md#inverse_volatility_weights)
- [`minimum_variance_weights`](../../documentation/research.md#minimum_variance_weights)
- [`diversification_ratio`](../../documentation/research.md#diversification_ratio)
- [`effective_number_of_bets`](../../documentation/research.md#effective_number_of_bets)
- [`portfolio_turnover`](../../documentation/research.md#portfolio_turnover)
- [`drifted_weights`](../../documentation/research.md#drifted_weights)
- [`portfolio_factor_exposure`](../../documentation/research.md#portfolio_factor_exposure)
- [`stress_scenario_pnl`](../../documentation/research.md#stress_scenario_pnl)
