# Bamboo TA — Pine Script Indicator Expansion 003

[Source map](sources.json) · [Function reference](../../documentation/indicators.md) · [Validation levels](../../documentation/validation_levels.md)

52 functions bring the registry to 350 public functions including utilities.
Each returns a DataFrame on the input index. Supply aligned, completed candles
in chronological order. For example, with an OHLCV DataFrame named `bars`:

```python
import bamboo_ta as bta

levels = bta.demarker(bars.high, bars.low, length=14, lookahead=False)
squeeze = bars.bta.donchian_squeeze(lookahead=False)
pipe = bta.IndicatorPipeline(lookahead=False)
pipe.add("momentum_pinball", prefix="short")
pipe.add("momentum_pinball", prefix="long", length=8)
features = pipe.run(bars.copy(), show_progress=False)
```

## TradingView review

Native V4 is pending. Load the six Pine v6 studies below separately on
**BINANCE:BTCUSDT, 1D**, using regular candles, UTC and full chart history.
Export chart data including indicator plots and Unix timestamps. Check the
first data row has zero in the column ending in `_bta_bar`. Keep the last
live row in the file. The importer drops it once. Keep the 12-digit precision
control and volume plot. Put only these CSVs in a new local directory.

[Batch 1](studies/batch_1.pine) · [Batch 2](studies/batch_2.pine) · [Batch 3](studies/batch_3.pine) · [Batch 4](studies/batch_4.pine) · [Batch 5](studies/batch_5.pine) · [Batch 6](studies/batch_6.pine)

From the repository root set `ARCHIVE` to the local SQLite archive. Use the
existing offline PineTS 0.13.2 installation. The first command verifies all
source revisions and prints a fresh evidence directory. Substitute that path
and the directory containing the six exports in the second command.

```bash
python tools/validate_expansion_003.py --archive "$ARCHIVE"
python tools/validate_expansion_003.py --archive "$ARCHIVE" \
  --evidence "$EVIDENCE" --exports "$EXPORTS" --interval 1D
```

Inspect each manifest, differences CSV and report. Review the chart, version,
precision, first available values, warm-up and exact event timing. Complete
the matching hash-bound files under `local/reviews/` only when verified.
Rerun the same export command. Exit 0 requires the requested level for all
102 configurations. Exit 1 indicates incomplete evidence and exit 2 a failure.
Keep inactive signals open until separately observed. One export per batch
is accepted per run. Never use a generated test fixture as native evidence.

## Scope and evidence

- **A–D.** The source map identifies all 52 original archive entries by author,
  URL, MPL-2.0 metadata, revision and SHA-256. These are independent numerical
  implementations. Original scripts remain in the archive. Retain the source
  notices and review any redistribution of source material separately.
  The overlap inventory marks the new IDs as ported. For example, Sortino
  uses the population deviation of returns capped at zero. SQN operates on
  rolling bar returns. Both differ from a trade-level performance report.
- **E–H.** Use the [ATR inventory](../../documentation/atr_variants.md).
  EMA and Wilder smoothing seed from a complete mean. Extrema use available
  history. Deviation is population-based. Division by zero generally yields
  missing values. Explicit neutral fallbacks include Donchian squeeze at 50
  and equal supply/demand on flat candles. Dense bars are the reference
  domain. Missing data tests cover interface safety, not native equivalence.
  Rolling calculations use vectorized windows. Stateful breakout resolution
  processes candles once. Browser, package exports and typing use the registry.
- **I–K.** [Tests](../../tests/test_expansion_003.py) cover alignment,
  missing data, repeated pipeline calls and future perturbations. The
  [independent formulas](../../tools/expansion_003_reference.py) use scalar
  windows and separately derived expressions. The [driver](../../tools/validate_expansion_003.py)
  tests PineTS on numerical companion studies. It makes partial extrema and
  missing percentile inputs explicit for PineTS and rescales small deviation
  inputs before reversing that scale. Direct PineTS runs differed during
  initialization and at precision boundaries. The native files retain Pine
  built-ins. The local V3 result covers 1,300 designed candles, 52 defaults
  and 50 alternates. Third Day Breakout and Trending Highs Lows have no
  alternate settings. A separate BTC daily formula comparison had no
  mismatches. Default evs_up, evs_down and bft_expired had no transitions
  on that history. All three are active in the designed paths.
- **L–O.** Preserve all 814 prior hashes and add 156 direct, accessor and
  pipeline outputs. Regression uses absolute 1e-9 and relative zero.
  Initial continuous comparisons permit four matching truncated decimals.
  Timings, signal values and missing positions must agree exactly. Keep raw
  records local. V4 requires the native exports and review above. V5 is outside
  this project.

## Interpretation

Outputs describe calculations and signal components. They omit drawing
styles, tables and chart offsets. For Exceptional Volume Spike the chart
markers require the spike flag together with the respective EMA cross.
Extreme Volumes returns relative volume, trigger and cumulative count.
Directional volume is an estimate based on candle shape. Fear and Greed
uses the MACD histogram and local OHLCV inputs.

Pivot Comparison carries levels forward from confirmation. Higher Order
Pivots waits one extra bar and tests third order at every first-order event.
ICC emits break, sweep, gap and block flags. Breakout Follow Through freezes
ATR at entry, checks failure before success and expires unresolved events
after the limit. Counts include entries and directional successes. Outcomes
are recorded only on resolution. For success fractions exclude any active
entry from its direction's denominator. Impulse Base defaults to the original
50% boundary. Its alternate threshold and the Bar Overlap smoothing length
are research options.

## Function index

| ID | Category | Function | Output columns |
| ---: | --- | --- | --- |
| 104450 | momentum | [demarker](../../bamboo_ta/momentum/demarker.py) | dem |
| 110721 | momentum | [momentum_pinball](../../bamboo_ta/momentum/momentum_pinball.py) | pinball, pinball_buy, pinball_sell |
| 1664 | momentum | [polychromatic_momentum](../../bamboo_ta/momentum/polychromatic_momentum.py) | pmi |
| 3909 | momentum | [ravi_fx_fisher](../../bamboo_ta/momentum/ravi_fx_fisher.py) | ravi_fisher |
| 4590 | momentum | [bounded_slope](../../bamboo_ta/momentum/bounded_slope.py) | slope_rsi |
| 4813 | momentum | [momentum_score](../../bamboo_ta/momentum/momentum_score.py) | mom_score |
| 83526 | momentum | [price_acceleration_momentum](../../bamboo_ta/momentum/price_acceleration_momentum.py) | pam |
| 112784 | momentum | [elemental_force](../../bamboo_ta/momentum/elemental_force.py) | elemental_force_value |
| 99769 | momentum | [denoised_momentum](../../bamboo_ta/momentum/denoised_momentum.py) | dn_momentum, dn_return, dn_average, dn_filtered, dn_source |
| 1225 | momentum | [filtered_momentum](../../bamboo_ta/momentum/filtered_momentum.py) | fmi_plus, fmi_minus |
| 5388 | momentum | [momentum_acceleration](../../bamboo_ta/momentum/momentum_acceleration.py) | ma_velocity, ma_acceleration |
| 19565 | momentum | [standardized_ma_difference](../../bamboo_ta/momentum/standardized_ma_difference.py) | sma_difference, sma_rank, sma_rank_ema |
| 135141 | momentum | [lbr_three_ten](../../bamboo_ta/momentum/lbr_three_ten.py) | lbr_spread, lbr_trend |
| 990 | volume | [exceptional_volume_spike](../../bamboo_ta/volume/exceptional_volume_spike.py) | evs_high, evs_low, evs_ema, evs_spike, evs_up, evs_down |
| 4599 | volume | [extreme_volumes](../../bamboo_ta/volume/extreme_volumes.py) | extreme_ratio, extreme_event, extreme_count |
| 29170 | volume | [hybrid_volume_spread](../../bamboo_ta/volume/hybrid_volume_spread.py) | hvs, hvs_signal, hvs_up, hvs_down, hvs_trend_up, hvs_trend_down |
| 34824 | volume | [supply_demand_volume](../../bamboo_ta/volume/supply_demand_volume.py) | sd_demand, sd_supply, sd_net |
| 50230 | volume | [volume_supported_regression](../../bamboo_ta/volume/volume_supported_regression.py) | vsr_fast, vsr_slow, vsr_buy, vsr_sell, vsr_buy_long, vsr_sell_long |
| 95120 | volume | [volume_momentum](../../bamboo_ta/volume/volume_momentum.py) | vol_momentum, vm_up, vm_down |
| 4597 | volume | [linearity_finder](../../bamboo_ta/volume/linearity_finder.py) | lf_volume, lf_deviation |
| 91981 | volume | [double_volume_oscillator](../../bamboo_ta/volume/double_volume_oscillator.py) | dvo_first, dvo_second |
| 121471 | volume | [dynamic_money_flow](../../bamboo_ta/volume/dynamic_money_flow.py) | dmf |
| 109436 | volume | [breakout_volume](../../bamboo_ta/volume/breakout_volume.py) | prior_volume_peak, volume_breakout |
| 92967 | volume | [price_volume_coherence](../../bamboo_ta/volume/price_volume_coherence.py) | pv_coherence, coherent_high, coherent_low |
| 123326 | volume | [fear_greed_oscillator](../../bamboo_ta/volume/fear_greed_oscillator.py) | fear_greed |
| 109112 | volume | [market_pressure_differential](../../bamboo_ta/volume/market_pressure_differential.py) | mpd, mpd_upper, mpd_lower |
| 5810 | volatility | [relative_volatility_measure](../../bamboo_ta/volatility/relative_volatility_measure.py) | rvm |
| 133104 | volatility | [donchian_squeeze](../../bamboo_ta/volatility/donchian_squeeze.py) | dc_squeeze, dc_compress, dc_expand |
| 1468 | volatility | [volatility_speedometer](../../bamboo_ta/volatility/volatility_speedometer.py) | vol_speed, vol_speed_mean |
| 114768 | volatility | [exertion_meter](../../bamboo_ta/volatility/exertion_meter.py) | exertion, exertion_limit |
| 116489 | volatility | [geometric_brownian_bands](../../bamboo_ta/volatility/geometric_brownian_bands.py) | gbm_mid, gbm_upper, gbm_lower |
| 64218 | volatility | [volatility_of_returns](../../bamboo_ta/volatility/volatility_of_returns.py) | return_volatility, return_volatility_ma |
| 126191 | volatility | [sortino_ratio](../../bamboo_ta/volatility/sortino_ratio.py) | sortino |
| 113082 | volatility | [system_quality_number](../../bamboo_ta/volatility/system_quality_number.py) | sqn |
| 125902 | volatility | [short_long_volatility](../../bamboo_ta/volatility/short_long_volatility.py) | slv_long, slv_short, slv_derivative |
| 14237 | volatility | [volatility_arbitrage](../../bamboo_ta/volatility/volatility_arbitrage.py) | va_roc, va_upper, va_lower |
| 123210 | volatility | [mean_open_close_percentage](../../bamboo_ta/volatility/mean_open_close_percentage.py) | oc_percent, oc_upper, oc_lower |
| 4815 | volatility | [value_chart](../../bamboo_ta/volatility/value_chart.py) | value_open, value_high, value_low, value_close |
| 29129 | volatility | [radiant_mean_reversion](../../bamboo_ta/volatility/radiant_mean_reversion.py) | radiant, radiant_buy, radiant_sell |
| 4377 | candles | [bar_overlap](../../bamboo_ta/candles/bar_overlap.py) | overlap_fraction, overlap_average |
| 4534 | candles | [third_day_breakout](../../bamboo_ta/candles/third_day_breakout.py) | td_inside, td_bull, td_bear |
| 2289 | trend | [pivot_comparison](../../bamboo_ta/trend/pivot_comparison.py) | pc_high, pc_low, pc_high_direction, pc_low_direction |
| 134407 | trend | [higher_order_pivots](../../bamboo_ta/trend/higher_order_pivots.py) | hop_high1, hop_high2, hop_high3, hop_low1, hop_low2, hop_low3 |
| 116388 | trend | [icc_market_structure](../../bamboo_ta/trend/icc_market_structure.py) | icc_bos_up, icc_bos_down, icc_sweep_high, icc_sweep_low, icc_gap_up, icc_gap_down, icc_block_up, icc_block_down |
| 133415 | trend | [breakout_follow_through](../../bamboo_ta/trend/breakout_follow_through.py) | bft_direction, bft_success, bft_failure, bft_expired, bft_up, bft_down, bft_up_ok, bft_down_ok |
| 22718 | trend | [consolidation_breakout](../../bamboo_ta/trend/consolidation_breakout.py) | cons_high, cons_low, consolidating, cons_long, cons_short |
| 22723 | trend | [volatility_contraction_breakout](../../bamboo_ta/trend/volatility_contraction_breakout.py) | body_range_pct, body_breakout |
| 125959 | trend | [mobo_bands](../../bamboo_ta/trend/mobo_bands.py) | mobo_mid, mobo_upper, mobo_lower, mobo_state, mobo_up, mobo_down |
| 5700 | cycles | [high_low_cycles](../../bamboo_ta/cycles/high_low_cycles.py) | hl_cycles |
| 4202 | trend | [high_low_difference](../../bamboo_ta/trend/high_low_difference.py) | hld_high, hld_low, hld_difference, hld_ema |
| 58886 | candles | [trending_highs_lows](../../bamboo_ta/candles/trending_highs_lows.py) | thl_bull, thl_bear, thl_reverse_up, thl_reverse_down |
| 130014 | candles | [impulse_base](../../bamboo_ta/candles/impulse_base.py) | body_fraction, is_base, is_impulse |

## Local performance sample

For each function, call its accessor once to warm up, then time five default
calls with `lookahead=False` on 5,000 rows of repeated bundled BTC daily data.
Use the median per function. In this environment the median across 52
functions was 1.50 ms. The longest median was 7.45 ms for Fear and Greed.
Repeated prices are for timing only. Use chronological, unrepeated inputs
for correctness checks.

## Local check totals

The 52 default functions expose 152 columns, including 60 discrete events,
states or counters. Default and alternate runs together compare 297 series.
On the designed input the independent mathematical comparison matched
378,573 finite values within the strict budget, with zero missing-position
differences. PineTS matched the same 378,573 values under the external
profile. Of those, 2,228 continuous comparisons used the initial four-decimal
rule. All discrete values matched exactly. No prefix exception applies to
stored baseline hashes or future changes to these functions.

The separate [Squeeze Momentum archive replay](../automated-pine-script-validation/README.md#interpretation)
retains its documented discrepancy on candle 20. It is outside this set of 52.
