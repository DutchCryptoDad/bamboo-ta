# Bamboo TA — Pine Script Indicator Expansion 006

The review covers 100 candidates. The 35 admitted functions add 124 columns,
including 44 discrete series. All 18 priority calculations are included.
The [catalog](../../documentation/indicators.md) documents the inputs,
output names, formulas, sources and examples for each function.

## Use

Supply ordered, closed candles on the desired timeframe. A single frequency
or lag is a feature. Scan multiple periods separately to compare cycle power.

```python
import bamboo_ta as bta

power = bta.goertzel(df["close"], period=20, length=40)["goertzel_power"]
slow = df.bta.autocorrelation(length=250, lag=10, prefix="slow")
pipeline = bta.IndicatorPipeline(lookahead=False)
pipeline.add("macd_as", prefix="fast").add("parkinson_volatility", length=20)
features = pipeline.run(df.copy(), show_progress=False)
```

## Verification scope

| Phase | Decision or reproducible check |
| --- | --- |
| A | Freeze the 100 archive IDs below, including the 18 requested calculations. |
| B | Verify archive revision and source SHA-256. Keep [replay identities](sources.json) for implemented studies. |
| C | Check notices, link to original authors and implement calculation logic independently. |
| D | Compare existing components, graph coverage and the intended signal. See the decisions below. |
| E | Define numeric columns and confirmation times separately from drawing instructions. |
| F | Implement Series inputs, parameter validation and aligned DataFrame results. |
| G | Export by category, regenerate stubs and check browser, accessor and pipeline bindings. |
| H | Test short histories, gaps, duplicate labels, flat prices and zero volume. |
| I | Test closed-bar prefix stability, changed future bars and exact events. |
| J | Compare [independent formulas](../../tools/expansion_006_reference.py) at default and alternate settings. |
| K | Run [PineTS studies](../../tools/validate_expansion_006.py) and separate archive checks. |
| L | Keep the 421 previous records, compare all 1,183 previous output hashes and review only additions plus the ATR inventory identity. |
| M | Run examples, smoke tests, both test suites and selective build verification. |
| N | Update the catalog, changelog, ATR guide and selective file list. |
| O | Distinguish V3 evidence from remaining source and timing work. |

Run from the repository root with the local PineTS runtime installed.
Pass a fresh external directory with `--output` to retain local evidence.

```bash
python tools/validate_expansion_006.py --archive "$ARCHIVE"
python -m pytest -q tests/test_expansion_006.py
python tools/indicator_baselines.py compare
```

V3 covers 70 configurations on the synthetic OHLCV fixture, using independent
array formulas and separate calculation-only PineTS studies. It applies the
[new-indicator precision policy](../../documentation/validation_levels.md).
Signals, missing positions and timing require exact matches. Existing
calculations retain absolute tolerance 1e-9, relative tolerance zero and exact
output hashes. No native TradingView export, strategy replay or profitability
claim is included.

Archive replay is a separate check. The local converter replayed 24 graphs
on synthetic and BTC daily data, partially extracted 27, found no numeric
target in two and blocked 47. A replay can miss the intended signal even
when every extracted plot runs. For 20 admitted graphs the validator also
compares one varying source series on the last 400 closed BTC daily rows.
The remaining 15 use isolated studies only. A blocked graph does not invalidate
a separately specified calculation. The table records the original graph
status before isolation.

### Interpretation

- Normalized Jurik follows the EMA recurrence in this script. RSI Bands
  levels are EMA and ATR price bands. CVD uses volume times candle body
  and a simplified profile, without trade-level order flow.
- Goertzel excludes the current candle. Autocorrelation returns one lag per
  call. Fractal Dimension uses adjacent prices normalized in one window,
  an analytical interpretation of the loop-local history expression.
- Garman–Klass–Yang–Zhang defaults to dimensionless log returns. Select
  `pine_variant=True` to reproduce the archived mixed-unit expression.
- Volatility Cone returns bounds at calculation time. Pi Cycle Top uses
  the caller's timeframe, so supply daily bars for the original daily study.
  Strat Candles rounds prices to nine decimals before strict comparisons.

## Implemented calculations

| ID | Archive title | Original graph | Public function |
| --- | --- | --- | --- |
| 126553 | Momentum Bias Index \[AlgoAlpha] | partial | `momentum_bias_index` |
| 100480 | MACD-AS | replayed | `macd_as` |
| 117768 | RSI chop filter | replayed | `rsi_chop_filter` |
| 50246 | Webby's RSI | replayed | `webbys_rsi` |
| 87621 | RedK_Relative (Dual) Rate Of Change v1 - RROC v1 | replayed | `redk_relative_dual_roc` |
| 84239 | RedK Slow_Smooth Average (RSS_WMA) | partial | `redk_slow_smooth_average` |
| 4954 | RedK Smooth And Lazy Moving Average (SALMA) | partial | `smooth_and_lazy_moving_average` |
| 96258 | Uhl MA Crossover System | blocked | `uhl_ma_crossover` |
| 109101 | Normalized Jurik Moving Average \[QuantAlgo] | replayed | `normalized_jurik_moving_average` |
| 86487 | TS Volatility-Adjusted EWMA | replayed | `volatility_adjusted_ewma` |
| 111225 | Absorption Bubbles | partial | `absorption_bubbles` |
| 101166 | CVD Divergence & Volume Profile | replayed | `cvd_divergence_volume_profile` |
| 132544 | Buying and Selling Smoothed with Histogram | replayed | `normalized_volume_pressure` |
| 88133 | Trend Continuation Signals \[AlgoAlpha] | replayed | `hull_trend_continuation` |
| 114875 | Pi Cycle Bitcoin top indicator | blocked | `pi_cycle_top` |
| 1976 | "The Stocashi" - Stochastic RSI + Heikin-Ashi | no numeric target | `stocashi` |
| 136945 | Color-Coded "The Strat" Candles | no numeric target | `strat_candles` |
| 82990 | Adaptive Price Zone Oscillator \[QuantAlgo] | replayed | `adaptive_price_zone_oscillator` |
| 82648 | Luminous Mean Reversion Channels \[Pineify] | replayed | `luminous_mean_reversion_channels` |
| 114752 | Mean Deviation Detector | replayed | `mean_deviation_detector` |
| 1442 | Volatility Compression Breakout | replayed | `volatility_compression_breakout` |
| 98809 | Momentum Weighted Bands &#124; NAL | replayed | `momentum_weighted_bands` |
| 121080 | FUNCTION: Goertzel algorithm / filter -- Calculate DFT of a specific frequency bin | blocked | `goertzel` |
| 88846 | Hilbert Transformer Indicator | blocked | `hilbert_transformer` |
| 125288 | autocorrelation_plot | partial | `autocorrelation` |
| 4298 | Fractal Dimension Index | partial | `fractal_dimension_index` |
| 126559 | R-Squared Trend Strength and Direction \[CHE] | blocked | `r_squared_trend_strength` |
| 122887 | Garman-Klass-Yang-Zhang Volatility Estimator | blocked | `garman_klass_yang_zhang` |
| 93173 | Parkinson's Volatility Estimator | blocked | `parkinson_volatility` |
| 117920 | Simple Volatility Cone | replayed | `volatility_cone` |
| 131546 | RSI bands - JD | replayed | `rsi_bands` |
| 121264 | Median MACD - Mattes | replayed | `median_macd` |
| 89698 | RSI + Normalized Fisher Transform with Signals | replayed | `rsi_normalized_fisher` |
| 1296 | Trendilo LSMA | replayed | `trendilo_lsma` |
| 96912 | William's ProGo indicator | replayed | `williams_pro_go` |

## Deferred candidates

These rows have no new public function or validation rating. Each decision
identifies the missing calculation, evidence or distinct use case.

| ID | Archive title | Original graph | Decision |
| --- | --- | --- | --- |
| 120968 | Divergence for many indicator v3 | partial | Map each oscillator and divergence type to its confirmation bar before combining them. |
| 64069 | Liquidity Pools | blocked | Pools can move or disappear after a sweep. Track creation and invalidation separately. |
| 63598 | Liquidity Sweep Hunter Algo \[AlgoAlpha] | blocked | Replay simultaneous sweep zones and expiry in their original order. |
| 5173 | Order Blocks with signals | blocked | Preserve each block's creation, mitigation and removal events. |
| 5418 | Market Profile with TPO | blocked | Define session resets and the distribution of time across price bins. |
| 5243 | Higher order Orderblocks + Breakerblocks + Range + Alerts | blocked | Separate higher-order blocks from breakers and their individual lifetimes. |
| 64051 | FVG Detector \[TradingFinder] Fair Value Gap-Imbalance-Mitigated | blocked | Track both boundaries through partial and complete gap fills. |
| 96409 | QM Signal \[TradingFinder] Quasimodo Pattern - Head and Shoulders | blocked | Confirm the pivot sequence before reporting a Quasimodo pattern. |
| 105047 | Equal High/Low (EQH/EQL) \[AlgoAlpha] | partial | Specify ties and pairing when several extrema qualify. |
| 2871 | Balanced Price Range (BPR) | blocked | Intersect active gaps without using their later extent. |
| 64198 | Support Resistance - Dynamic v2 | partial | Freeze support and resistance clusters as known on each bar. |
| 106297 | Trend Lines | blocked | Backdated line anchors need separate detection times. |
| 132798 | ZigZag with Fibonacci Levels | blocked | The final ZigZag leg can move and change Fibonacci levels. |
| 117951 | Wedge Maker | blocked | Wedges require two confirmed pivot sequences and a causal intersection. |
| 113793 | Multi Level ZigZag Harmonic Patterns | blocked | Validate pattern ratios separately across ZigZag depths. |
| 111131 | Ranges and Breakouts \[AlgoAlpha] | blocked | Range extension and overlapping breakouts need a state replay. |
| 5023 | Gann Fan | blocked | Choose a time and price scale independent of chart geometry. |
| 109957 | Peak Reaction Zones \[BigBeluga] | blocked | Reaction zones need immutable first-touch events. |
| 118156 | Price Change Rate by Pivot Points - Dynamic | blocked | Separate pivot confirmation from the earlier price-change label. |
| 104757 | Supply and Demand Zones | blocked | Define independent supply and demand zone invalidation rules. |
| 64091 | RSI Swing Indicator | blocked | Swing labels can be moved to a later RSI extreme. |
| 64041 | Delta-RSI Oscillator Strategy | blocked | Check polynomial derivatives, matrix conditioning and strategy timing separately. |
| 101165 | RSI Support & Resistance Breakouts with Orderblocks | replayed | The replayed average misses the breakout logic stored in mutable boxes. |
| 99118 | ADX Divergence and Gap Monitor \[theUltimator5] | replayed | ADX and directional indices overlap existing outputs. Verify extra gap and shading events independently. |
| 132083 | Z-Score Adaptive Connors RSI | partial | Verify adaptive rank windows and zero deviation behavior before adding another Connors variant. |
| 82547 | ADX Volatility Waves \[BOSWaves] | blocked | Reproduce wave boundaries and state changes across ADX regimes. |
| 94404 | Triple Smoothed Signals \[AlgoAlpha] | partial | Compare each smoothing stage with existing filters and verify startup. |
| 111095 | Bollinger Bands MTF & Kalman Filter &#124; Flux Charts | blocked | Align requested higher-timeframe closes and Kalman state. |
| 87737 | AI Adaptive Money Flow Index (Clustering) \[AlgoAlpha] | blocked | Check clustering initial conditions, ties and empty clusters. |
| 102528 | Savitzky Flow Bands \[ChartPrime] | partial | Verify polynomial coefficients at the trailing edge and exclude centered future data. |
| 114925 | OBV Divergence Indicator \[TradingFinder] On-Balance Vol Reversal | blocked | Align OBV pivot events with confirmation instead of the earlier labels. |
| 64097 | Smart Money Interest Index \[AlgoAlpha] | partial | Check PVI and NVI seeds before normalizing interest. |
| 100318 | Renko Weis Wave Volume | blocked | Define how several Renko bricks share one candle's volume. |
| 107917 | Dynamic Volume Trace Profile \[ChartPrime] | partial | Freeze the live price bins for each bar rather than reconstructing the last chart. |
| 5594 | Volume Pressure Analysis | partial | Validate the volume allocation and time aggregation independently. |
| 129825 | Fibonacci Volume Profiles \[AlgoAlpha] | blocked | Confirm the swing range before allocating a Fibonacci profile. |
| 125856 | PVSRA Study | replayed | The stopping rule tests whether a price ratio is negative. Positive prices never select that branch. |
| 64109 | Twin Range Filter | blocked | Verify both recursive range filters and the alternating entry state. |
| 90803 | Arc VWAP Supertrend \[BOSWaves] | partial | Reproduce VWAP reset points and the trailing arc independently. |
| 64116 | Williams Fractal Trailing Stops | blocked | Check when a confirmed fractal can first move a stop. |
| 85411 | Trend Magic Enhanced \[AlgoAlpha] | partial | Separate the additional signals from the underlying trend filter. |
| 57005 | SuperTrend Weighted by Divergence | partial | Divergence weights must only change after pivot confirmation. |
| 103384 | Progressive Trend Tracker | blocked | Validate the recursive tracker and compare with existing trailing stops. |
| 122053 | Trend Quality | blocked | Establish the requested series and its availability on the chart clock. |
| 5188 | RedK Auto-Stepping Ladder Trader | blocked | Define multiple step crossings inside a single candle. |
| 120645 | Bollinger OTT Spread | blocked | Verify both recursive OTT states and their lag before taking the spread. |
| 93475 | Tweezers and Kangaroo Tail | blocked | Verify wick boundaries, equal prices and pattern precedence. |
| 64095 | Session High and Session Low | blocked | Session definitions need an explicit timezone and daylight-saving policy. |
| 110967 | Stochastic Candles | blocked | The chart encodes a grid of stochastic windows. Select a distinct numeric aggregation first. |
| 134030 | Point and Figure (PnF) Chart | partial | Resolve multiple boxes and reversals inside a single candle. |
| 120186 | No gaps candles | blocked | Verify cumulative adjustments and reset behavior against a continuous-price fixture. |
| 95738 | IB First Hour | blocked | Initial balance requires intraday session data and confirmed first-hour boundaries. |
| 107644 | Candle Body Momentum \[UkutaLabs] | replayed | The two EMA overlays are already available by applying EMA to open and close. |
| 136764 | Price Heat Meter \[ChartPrime] | partial | Separate the heat score from last-bar annotations and test normalization. |
| 100438 | Bias And Sentiment Strength (BASS) Indicator by mattzab | partial | Verify the composite weights and missing inputs before accepting a combined score. |
| 132043 | Rolling ATR Bands &#124; Flux Charts | partial | Establish when rolling bands reset and signals become final. |
| 127460 | Resampling Reverse Engineering Bands \[DW] | blocked | Reconstruct completed resampling buckets and check the reverse mapping. |
| 110924 | Phase Exhaustion Reversal \[BullByte] | partial | Establish when the evolving exhaustion phase becomes a fixed reversal. |
| 109723 | John Ehlers - The Price Radio | blocked | Check modulation and demodulation filters separately, including zero envelope. |
| 88633 | \[blackcat] L1 Jon Andersen Standard Error Bands | blocked | Compare smoothed regression errors with existing regression channels. |
| 125449 | Volume-Adjusted Schaff Trend Cycle (VASTC) | blocked | Verify volume weighting and both stochastic stages against a flat-volume fixture. |
| 117132 | SuperSmoother MA Oscillator | partial | Check recursive SuperSmoother initial conditions and oscillator normalization. |
| 121297 | MACD VWAP Indicator | partial | Establish VWAP anchors and independent divergence confirmation bars. |
| 63418 | Koncorde Plus | partial | Separate component flows from backdated divergence markers. |
| 89440 | Momentum Trail Oscillator \[AlgoAlpha] | partial | Verify oscillator trail transitions and overlap with other trailing filters. |
