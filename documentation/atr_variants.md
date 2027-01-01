# ATR and True Range Variant Inventory

This inventory is a preservation document, not a normalization plan. Bamboo-TA
contains intentional ATR and True Range variants because several indicators are
ports of specific TradingView Pine scripts or other published formulas.

## Non-negotiable compatibility rule

Do not replace an indicator's ATR, True Range, smoothing, seed, warm-up, rounding,
or missing-value behavior merely to make it consistent with another indicator.
For a Pine-derived indicator, the source script and its previously established
numerical parity are the contract. Refactoring is allowed only after a before/after
comparison proves that every affected output remains equal within the documented
tolerance.

TradingView documents `ta.atr(length)` as `ta.rma(ta.tr(true), length)`. Its
reference implementation seeds `ta.rma` with an SMA, then applies the recursive
`alpha = 1 / length` update. That definition does not imply that every Pine script
uses `ta.atr`; scripts can and do smooth True Range with SMA, EMA, custom
recurrences, or filters.

Official references:

- <https://www.tradingview.com/pine-script-reference/v6/#fun_ta.atr>
- <https://www.tradingview.com/pine-script-reference/v6/#fun_ta.rma>
- <https://www.tradingview.com/pine-script-docs/language/built-ins/#built-in-variables>

## Exact smoothing families currently present

| Family | Current Bamboo-TA calculation | Seed and warm-up characteristics |
| --- | --- | --- |
| Shared `calculate_atr` | `TR.rolling(length).mean()` | Full-window SMA; warm-up NaNs |
| Public early SMA ATR | `TR.rolling(length, min_periods=1).mean()` | Expanding early window; no full warm-up |
| Full-window SMA ATR | `TR.rolling(length).mean()` | Full-window SMA; warm-up NaNs |
| Dynamic-window SMA TR | `TR.rolling(length, min_periods=1).mean()` | Deliberate Pine-style dynamic early window where noted |
| Shared `calculate_rma` | `TR.ewm(alpha=1/length, adjust=False, min_periods=length).mean()` | Pandas recursive state begins at the first observation; output is hidden until `length` observations |
| Local SMA-seeded RMA | SMA of the first `length` observations, then `(previous * (length - 1) + current) / length` | Explicit Pine-reference seed and full warm-up |
| Local first-value RMA | `ewm(alpha=1/length, adjust=False)` or equivalent loop | First True Range seeds recurrence; values are available immediately unless hidden later |
| EMA ATR | `TR.ewm(span=length, adjust=False).mean()` | EMA alpha `2/(length+1)`; first-value seed |
| Selectable ATR | Indicator parameter chooses SMA, EMA, RMA, WMA, or raw high-low range | Behavior is part of the public indicator configuration |
| Filtered True Range | Indicator-specific recursive/Gaussian filter applied to TR | Not interchangeable with moving-average ATR |

The shared `calculate_rma` implementation and an explicitly SMA-seeded local RMA
are not assumed to be interchangeable. This inventory records what exists; it
does not authorize changing either implementation.

## Pine-derived consumers with recorded provenance

| Indicator/module | Preserved ATR or TR behavior | Recorded source intent |
| --- | --- | --- |
| `trend/adaptive_supertrend.py` | Shared RMA for SuperTrend and DMI ATR; separate SMA(TR) for its Keltner compression calculation | Comments explicitly map RMA paths to Pine `ta.atr`/`ta.dmi` and the KC path to `ta.sma(ta.tr, 20)` |
| `trend/evasive_supertrend.py` | Shared RMA of standard TR | LuxAlgo Evasive SuperTrend Pine conversion |
| `trend/extreme_hma_atr_bands.py` | Shared RMA of standard TR, then multiplier | MisinkoMaster Pine conversion |
| `trend/gk_trend_ribbon_spring_and_prepare_hud.py` | Shared RMA of standard TR | TradingView Pine conversion recorded in the module |
| `trend/halftrend.py` | Shared RMA of standard TR; ATR is halved before channel deviation is applied | TradingView HalfTrend port; source comment explicitly identifies Pine `ta.atr` intent |
| `trend/jurik_ma_trend_breakouts.py` | Local SMA-seeded RMA of standard TR | BigBeluga Pine conversion; ATR is used for pivot-distance filtering |
| `trend/neural_probability_channel.py` | Local SMA-seeded RMA of standard TR; blended 50/50 with mean deviation | AlgoPoint Pine conversion |
| `trend/smart_pivot_trend.py` | Shared RMA of standard TR | Smart Pivot Trend Pine conversion |
| `trend/supertrend_recovery.py` | Shared RMA of standard TR | LuxAlgo Pine conversion |
| `trend/swing_flow_indicator.py` | Shared RMA of standard TR with fixed length 200, multiplied by `bands` | ChartPrime Pine conversion |
| `trend/volume_weighted_trend.py` | Shared RMA of standard TR using `vwma_length` | QuantAlgo Pine conversion |
| `trend/z_score_predictive_zones.py` | Shared RMA of standard TR using `signal_atr_length` | AlgoPoint Pine conversion |
| `volatility/volatility_contraction_score.py` | Two SMA(TR) windows with `min_periods=1`; their ratio contributes to the score | Pine conversion; comments record dynamic `min(bar_count, length)` early-window behavior |

These entries must retain their source-specific semantics even when another
public Bamboo-TA ATR function behaves differently.

## Other direct ATR and ATR-like consumers

Provenance in this table is not currently recorded as a specific Pine source in
the module. The formula is nevertheless existing public behavior and must not be
changed without a named baseline and before/after evidence.

| Indicator/module | Preserved ATR or TR behavior |
| --- | --- |
| `utils.py::calculate_atr` | Full-window SMA of standard TR |
| `volatility/average_true_range.py` | SMA of standard TR with `min_periods=1` |
| `volatility/aberration_bands.py` | Uses shared full-window SMA `calculate_atr` |
| `volatility/keltner_channel.py` | SMA of standard TR with `min_periods=1`; EMA price center |
| `volatility/normalized_average_true_range.py` | EMA (`span=length`) of standard TR, normalized by close |
| `momentum/moving_average_convergence_divergence_v.py` | First-value RMA-style `ewm(alpha=1/atr_window)` of standard TR |
| `momentum/pretty_good_oscillator.py` | EMA (`span=length`) of standard TR |
| `momentum/ttm_squeeze.py` | Selectable SMA or EMA of standard TR; can intentionally use smoothed high-low range instead when `use_tr=False` |
| `momentum/ttm_squeeze_pro.py` | Indirectly uses three `keltner_channel` calculations at different multipliers |
| `momentum/waddah_attar_explosion_atr.py` | Local first-value RMA-style `ewm(alpha=1/100)` of standard TR, multiplied by 3.7 for the dead zone |
| `trend/average_directional_index.py` | Full-window SMA of standard TR; DM and ADX use separate exponential smoothing |
| `trend/chande_kroll_stop.py` | `trading_view_mode=True`: first-value RMA-style `ewm(alpha=1/length)`; otherwise full-window SMA |
| `trend/choppiness_index.py` | SMA of TR over `atr_length`, then rolling sum over `length`; default `atr_length=1` preserves raw TR before summation |
| `trend/moving_average_shift.py` | Full-window SMA of standard TR only when ATR filtering is enabled |
| `trend/pivot_point_supertrend.py` | Custom first-TR-seeded Wilder recurrence rounded to 9 decimals on every update |
| `trend/pmax.py` | Full-window SMA of standard TR |
| `trend/ssl_channels_atr.py` | SMA of standard TR with `min_periods=1` |
| `trend/supertrend.py` | Public `atr_mamode` selects SMA, EMA, first-value RMA, or WMA; default is RMA |
| `trend/ut_bot.py` | Full-window SMA of standard TR |
| `trend/volumatic_variable_index_dynamic_average.py` | Explicit first-TR-seeded `alpha=1/atr_length` recurrence; missing TR carries the previous ATR |
| `volume/vwap_divergence.py` | Local full-window SMA of NumPy-computed standard TR |
| `trend/gaussian_channel.py` | Pole/Gaussian filter applied directly to True Range, optionally using reduced-lag and fast-response modes; not a moving-average ATR |

## True Range users that do not calculate ATR

These are included to prevent a future broad ATR refactor from accidentally
changing adjacent True Range formulas.

| Indicator/module | Use of True Range |
| --- | --- |
| `volatility/true_range.py` | Public unsmoothed standard TR series |
| `utility/indicator_mixin.py` | Shared unsmoothed TR helper |
| `momentum/ultimate_oscillator.py` | Rolling sums of buying pressure divided by rolling sums of TR at three windows |
| `trend/vortex_indicator.py` | Rolling sum of TR is the Vortex denominator |

## ATR consumers that do not define the ATR calculation

- `utility/calculate_atr_stop_loss_take_profit.py` consumes a caller-selected
  ATR column. Its example creates a simple high-low rolling mean, but the function
  does not calculate or mandate an ATR variant.
- `bamboo_ta/__init__.py::test_indicator` creates a synthetic ATR-like fixture
  column solely to satisfy indicators requiring an `atr` input during smoke tests.
  It is not a public indicator formula.

## Maintenance procedure

When adding or modifying an ATR/TR-dependent indicator:

1. Record the source indicator or formula in its module docstring.
2. Record its exact TR definition, smoother, alpha/span, seed, warm-up, rounding,
   missing-value behavior, and relevant mode parameters in this inventory.
3. Preserve an original-source output fixture or an independent analytical
   baseline when licensing permits.
4. Run the baseline before and after any refactor and use `1e-9` absolute
   tolerance for like-for-like floating-point values unless the source requires
   a different rounding contract.
5. Do not migrate the indicator to a shared helper unless equivalence is proven
   across warm-up and steady-state rows.

## Pine Script Indicator Expansion 001

| Module | Range and smoothing | Source intent |
| --- | --- | --- |
| `volatility/atr_percentile_rank.py` | Candle range without a previous close, then true range. Seed Wilder smoothing from the first full mean. Rank against preceding bars. | Zettt, ATR Percentile Rank, Pine v5. |
| `volatility/chandelier_exit.py` | Same seeded Wilder ATR with the high and low window length. No stop ratchet. | Rohit_Garg, Chandelier Exit, Pine v4. |
| `volatility/schwager_volatility_ratio.py` | Unsmoothed true range over the trailing high-low span extended by the preceding close. No first-bar fallback. | ceyhun, Volatility Ratio, Pine v4. |

## Pine Script Indicator Expansion 002

| Module | Range and smoothing | Source intent |
| --- | --- | --- |
| `momentum/larry_williams_proxy_index.py` | Candle range without a prior close, then true range. SMA-seeded Wilder ATR. | Normalize the open-minus-close EMA using the same period. |
| `volume/volume_range_imbalance.py` | Compare the raw high-low range with SMA-seeded Wilder ATR including gaps. | Separate the anomaly threshold from the prior-bar width test. |

## Pine Script Indicator Expansion 003

Chart ATR below uses the candle range without a previous close and true range
thereafter. The first complete mean seeds Wilder smoothing.

| Module | Range and smoothing | Source intent |
| --- | --- | --- |
| `momentum/ravi_fx_fisher.py` | Fast and slow chart ATR. | Scale the WMA spread before the bounded transform. |
| `volume/fear_greed_oscillator.py` | Standardized chart ATR. | Weight one of four sentiment components. |
| `volume/market_pressure_differential.py` | Scaled chart ATR. | Project pressure around the close. |
| `volume/dynamic_money_flow.py` | Raw true range with no first-bar fallback. | Scale return and residual pressure before Wilder smoothing. |
| `volatility/relative_volatility_measure.py` | Six chart ATR windows. | Combine short and long volatility. |
| `volatility/volatility_speedometer.py` | Fixed 14-bar chart ATR. | Compare change against lagged ATR. |
| `volatility/exertion_meter.py` | Previous chart ATR. | Scale high and low extensions. |
| `volatility/radiant_mean_reversion.py` | Chart ATR at the Hull length. | Set channel width. |
| `trend/breakout_follow_through.py` | Chart ATR frozen on entry. | Evaluate the following bars against fixed targets. |
| `trend/consolidation_breakout.py` | Current chart ATR. | Bound the consolidation range. |

## Pine Script Indicator Expansion 006

Each calculation uses the high minus low when the preceding close is missing.
The Wilder average starts from the mean of the first window.

| Module | Behavior | Source intent |
| --- | --- | --- |
| `trend/volatility_adjusted_ewma.py` | Chart ATR relative to close. | Adapt the exponential smoothing span. |
| `volatility/rsi_bands.py` | Chart ATR at the selected length. | Scale RSI price levels. |
| `volatility/luminous_mean_reversion_channels.py` | Multiplied chart ATR. | Set the step for channel resets. |
| `volatility/volatility_compression_breakout.py` | Fixed 14-bar chart ATR. | Scale Keltner channel width. |

## Pine Script Indicator Expansion 007

| Module | Behavior | Source intent |
| --- | --- | --- |
| `trend/trend_magic_enhanced.py` | Simple mean of true range with first high minus low. | Offset the CCI stop. |
| `trend/adx_divergence_gap_monitor.py` | Wilder mean with missing first true range. | Normalize directional movement. |
| `trend/divergence_weighted_supertrend.py` | Wilder chart ATR. | Reduce the multiplier after opposing divergence. |
| `trend/redk_auto_stepping_ladder.py` | Chart ATR sampled on ladder changes. | Freeze the envelope until the next step. |
| `momentum/super_smoother_ma_oscillator.py` | Chart ATR over 20 bars. | Gate oscillator crossings. |
| `volatility/fair_value_gap_detector.py` | Chart ATR on the formation bar. | Require a large middle candle. |
| `volatility/rolling_atr_bands.py` | Chart ATR followed by three-bar Wilder smoothing of each edge. | Identify breaks and wick retests. |
| `candles/tweezers_and_kangaroo_tail.py` | Chart ATR over 50 bars. | Require room for a reversal tail. |

## Pine Script Indicator Expansion 008

| Module | Behavior | Source intent |
| --- | --- | --- |
| `candles/redk_bar_strength.py` | True range with first high minus low. | Separate the eight directional bar scores for location, body, two-bar movement, true range and volume. |
| `volatility/atr_price_distance.py` | Wilder ATR with first high minus low. | Express absolute distance from the closing mean in Wilder ATR units. |
| `volatility/exhaustion_rebound.py` | Wilder ATR with first high minus low. | Combine prior ATR-adjusted low extremes with lagged volatility. |
| `trend/jim_berg_volatility.py` | Wilder ATR with first high minus low. | Compute Jim Berg entry and exit levels, a rolling volatility stop and a high EMA target. |
| `volatility/atr_caterpillar.py` | Wilder ATR with first high minus low. | Track single and double ATR boundaries around the closing average. |
| `volatility/range_spike_ladder.py` | Simple mean of true range with missing first bar. | Return the two highest spike envelopes at three and four times the base period using simple true range without first-bar fallback. |
| `volume/volume_climax.py` | Wilder ATR with first high minus low. | Require a half-range body, twice chart ATR, a doubled previous range and a three-bar volume surge. |
| `volatility/wilder_weighted_channel.py` | Wilder ATR with first high minus low. | Offset separately weighted highs and lows by two and two and a half Wilder ATR units. |
| `volume/closing_volume_filter.py` | Wilder ATR with first high minus low. | Separate two small close changes from high volume with a firm close. |
| `volatility/true_range_quarter_channel.py` | Wilder ATR with first high minus low. | Classify closes beyond the inner quarter boundaries of a two-ATR channel. |
| `candles/pipe_reversals.py` | Simple mean of true range with missing first bar. | Detect the first qualifying pair of overlapping wide candles near similar lows or highs. |
| `volume/true_range_momentum_volume.py` | Simple mean of true range with missing first bar. | Scale momentum by average true range times average volume. |
| `volatility/atr_probability_index.py` | Wilder ATR with first high minus low. | Estimate the source tail score for an 8.5 ATR move from pooled highs and lows over at least eight bars. |
| `volatility/atr_momentum.py` | Wilder ATR with first high minus low. | Identify volatility expansion when the short Wilder ATR exceeds its long counterpart. |
| `trend/jkk_ranging_filter.py` | Wilder ATR with first high minus low. | Measure absolute EMA separation in chart ATR units. |
| `trend/volume_volatility_strength.py` | Wilder ATR with first high minus low. | Weight the signed ATR distance to the price EMA by relative exponential volume. |
| `volatility/volatility_zscore.py` | Wilder ATR with first high minus low. | Standardize Wilder ATR using a rolling population deviation. |
| `trend/dual_volume_rma_bands.py` | Wilder ATR with first high minus low. | Build ATR bands around two volume-weighted Wilder typical prices. |
| `trend/redk_williams_channel.py` | Wilder ATR with first high minus low. | Offset the trailing range midpoint by 2.236 chart ATR units. |

## Road to 1001

| Module | Range and smoothing | Use |
| --- | --- | --- |
| `analytics/vwap_distance_in_atr.py` | Mean true range with missing initial range. | Scale the distance to volume-weighted closing price. |
| `pine_studies/aegis_power_candles.py` | Wilder ATR with first high minus low. | Classify candle bodies against a trend EMA and test Keltner breakouts confirmed by price direction. |
| `pine_studies/atr_expansion_direction.py` | Wilder ATR with first high minus low. | Require ATR above its scaled rolling average and classify direction relative to an exponential trend. |
| `pine_studies/atr_tail_bands.py` | Wilder ATR with first high minus low. | Compare upper minus lower wick in ATR units with a moving average and population- deviation bands. |
| `pine_studies/aura_squeeze.py` | Seeded EMA of true range with initial high minus low. | Detect compression and release when the Bollinger width moves inside or outside an exponential true-range envelope. Both share an EMA center. |
| `pine_studies/bang_for_buck.py` | Simple mean of true range with initial high minus low. | Express mean true range per hundred units of invested capital, then compare with trailing extrema. |
| `pine_studies/dominant_directional_atr.py` | Wilder averages of true range gated by close direction. | Apply Wilder smoothing to true ranges split by close direction, then retain the stronger side with its sign. |
| `pine_studies/dual_center_squeeze.py` | EMA of raw true range without first-bar fallback. | Require both SMA-based Bollinger bounds inside a Keltner channel centered on an EMA with exponentially smoothed true range. |
| `pine_studies/edward_dynamic_channel.py` | Wilder ATR with first high minus low. | Require a close beyond the prior channel by an ATR buffer and on the correct side of the EMA. Unreachable same-bar retests are omitted. |
| `pine_studies/gamma_inspired_walls.py` | Wilder ATR with first high minus low. | Wrap an EMA with ATR walls and mark entry into the range. This is a price proxy without options data. |
| `pine_studies/liquidity_flow_zones.py` | Wilder ATR with first high minus low. | Require an ATR-buffered breach and a close back across the last confirmed pivot. The pivot becomes available only after depth right bars. |
| `pine_studies/long_wick_trial.py` | Wilder ATR with first high minus low. | Compare the EMA of the candle range with Wilder true range at two horizons and average each spread with its lag. |
| `pine_studies/lumina_trend_channel.py` | Wilder ATR with first high minus low. | Add and subtract ATR widths around a volume-weighted mean and detect close breakouts. |
| `pine_studies/multi_band_breakout.py` | Wilder ATR with first high minus low. | Smooth ATR-expanded price extremes and require the band to reach a prior extreme when its center crosses the signal. |
| `pine_studies/price_exhaustion.py` | Wilder ATR with first high minus low. | Multiply the MACD line in ATR units by smoothed stochastic location to weight momentum by price position. |
| `pine_studies/profit_trailing_stop.py` | Wilder ATR with first high minus low. | Offset the highest low and lowest high by ATR. Compare price with profit levels anchored at the previous typical price. |
| `pine_studies/three_four_bar_plays.py` | Wilder ATR with first high minus low. | Require a large ATR breakout, one or two compact pauses and a confirming high and close. The source compares highs on both sides. |
| `pine_studies/webby_tightness.py` | Wilder ATR with first high minus low. | Compare three long and three short Wilder ranges with a bounded difference ratio. Positive values mean short-term compression. |
| `research/_examples.py` | Fixed synthetic ATR of 2.0. | The sizing example accepts a supplied ATR in price units. It never recalculates the series. |
