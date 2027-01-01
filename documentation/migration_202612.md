# Migrating Bamboo TA from 1.3.4 to 202612

This guide compares the original 1.3.4 source at `550b331` with release `202612`.
The baseline for this comparison is independent of the PyPI release `202611`.
All 267 public function names, existing parameter names, positional
order and defaults are retained. The corrected outputs below can change trades
even when the call is unchanged. Rebuild cached features for the affected
indicators and compare signals on identical candles before reusing a strategy.

## Parameter discovery and optimization

`bta.parameter_aliases(indicator)` returns a fresh dictionary mapping each
alternative spelling to the canonical parameter on that route. Pass a public
name for direct or pipeline use, or a bound method for the pandas accessor.
The direct function also exposes `__bta_aliases__`. An empty mapping means
there are no parameter aliases. Pipeline result aliases name outputs and
serve a different purpose.

```python
import inspect
import bamboo_ta as bta

fn = bta.relative_strength_index
assert bta.parameter_aliases(fn) == {"length": "period"}
assert bta.parameter_aliases("relative_strength_index") == {"length": "period"}
assert bta.parameter_aliases(df.bta.relative_strength_index) == {"period": "length"}

aliases = bta.parameter_aliases(fn)
controls = {"lookahead", "prefix", "offset", "fillna"}
defaults = {
    key: param.default
    for key, param in inspect.signature(fn).parameters.items()
    if key not in aliases and key not in controls
    and param.default is not inspect.Parameter.empty
}
rsi = fn(df["close"], **defaults, lookahead=False)
```

Discover parameters from the direct function. Dynamic accessor methods
accept keyword arguments and may expose only a generic signature. Remove
alias keys **before** constructing a search space. Select tunable inputs
explicitly from the remaining parameters. Required parameters such as
`st_dev.period` still need a value. Include the canonical parameter values,
data identity, calculation mode, output settings and library revision in
cache keys. Invalidate old results after a formula or timing change.

| Direct RSI arguments | Result |
| --- | --- |
| `period=14`, or just `length=14` | One 14-bar RSI |
| `period=14, length=None` | Ignore the unused alias |
| `period=14, length=14` | One 14-bar RSI |
| `period=14, length=21` | Reject the conflict |

A null alias means omitted. Passing a real canonical default and a different
alias still raises. When modifying an auto-generated configuration, change
the canonical value directly. The pipeline stores the canonical spelling.
The Bollinger Bands accessor accepts `std` for `std_dev` under the same rules.

| Canonical direct name | Functions also accepting length |
| --- | --- |
| period | gaussian_channel, hansen_heiken_ashi, hull_moving_average, least_squares_moving_average, percent_price_channel, price_channel, range_filter, rate_of_change, relative_strength_index, rolling_moving_average, st_dev, zero_exponential_moving_average, zero_lag_exponential_moving_average |
| window | chaikin_money_flow, dynamic_exhaustion_bars, exhaustion_candles, force_index, kaufmans_adaptive_moving_average, money_flow_index, relative_volume, stochastics_oscillator, volume_weighted_average_price, z_score |

Keep independent inputs separate. Ichimoku retains `tenkan=9`, `kijun=26`
and `senkou=52`. Stochastic RSI uses `length_rsi=14` for RSI and
`length_stoch=14` for its rolling range. PMAX uses `period` for ATR and
`length` for the moving average. None of these pairs are aliases.

## Four accepted calculation changes

| Indicator | What to check in an existing strategy |
| --- | --- |
| Ichimoku Cloud | Historical default lines are unchanged. The projection uses candle spacing and contains kijun minus one rows, 25 by default. The trailing empty row is gone. Stop assuming 26 rows or business days. For irregular timestamps pass the intended cadence, such as `freq="5min"`. Check offset and fill across the history/projection boundary. |
| Polynomial Regression Clustering | Direct least squares replaces the pseudoinverse of the normal equations. The more stable fit is retained. Old fits and projections can differ by more than 1e-9. Check threshold crossings and invalidate cached regression features. The ongoing baseline tolerance remains 1e-9. |
| Volumatic VIDYA | Lower pivots use closes and upper pivots use highs. Equal extrema select the last occurrence. Recheck strategies using either flag. In backtest mode flags appear after pivot_right_bars candles. Avoid delaying them twice. |
| Double MACD X | Fractals now include confirmations on the last two candles. The window is honored and must be an odd integer of at least three. Recheck all divergence signals, particularly if the configured width differed from five. |

Before the Get Min Max index correction, a comparison with 1.3.4 found 264 of 267 identical direct outputs
on the 1,200-row reference data and 263 of 267 on 1,500 BTC/USDT daily candles.
Double MACD X differed only on the latter in these two default runs. The
largest absolute regression-fit differences were about 3.80e-8 and 0.46618
respectively. These are sample observations and do not bound future differences.

The current default manifest preserves 263 of the 267 original reference
digests. The additional difference is the Get Min Max index. Its values
are unchanged. See the [historical strategy comparison](historical_compatibility.md)
for effects on signals and trades.

## Existing calls and signal availability

* **RSI** uses the requested accessor drift. With `drift=5`, read
  `RSI_14_D5` instead of `RSI_14`. Use a positive integer. The default drift
  of one keeps the same name and adjusted exponential weighting.
* **Nadaraya-Watson Smoothers** keeps both trailing normalization modes.
  With `repaint=False`, comparisons wait until both values have complete
  windows. Flat-price rounding noise no longer generates trend changes.
  Recheck early entries, reversals and gaps. Bandwidth must be positive and finite.
* **Pump Dump Protection** retains timestamps when computing rolling RSI.
  Previously missing values may now be valid. **LELEDC Major Minor** retains
  row count and labels. It waits for the full previous window before marking
  extremes, including on short histories.
* **Offsets, fills and prefixes** preserve legacy conventions when the policy
  is omitted. Both explicit modes use one shift followed by fill and prefix.
  For Center of Gravity, Chande Forecast Oscillator, Commodity Channel Index
  and Coppock Curve, legacy offset 2 delays four candles. Explicit modes delay
  two. Check column names for prefixes that previously joined without an
  underscore. Numeric fill and forward fill apply to calculated output.
  Review warm-up periods before trading.
* **Moving averages** retain their route-specific defaults. Direct and
  pipeline SMA and EMA use 21. Explicit accessors use 20 and 12 respectively.
  Set the same length across routes when comparing results.
* **Accessor writes** reject duplicate destinations and index mismatches.
  Use a unique prefix or `overwrite=True` to replace an indicator column.
  Existing OHLCV columns remain protected.
* **Pipelines** resolve dependencies in sequential and parallel runs.
  When a name is repeated use `get_result("relative_strength_index", occurrence=0)`
  or assign distinct result aliases. The old implicit last-result lookup is
  ambiguous and now raises.

## Backtest mode

Omitting `lookahead` preserves the development branch's default behavior,
including the approved fixes. It does not undo the changes from 1.3.4.
Use `lookahead=False` on closed, chronological candles to request causal
variants. This rejects backward fills and negative offsets, selects uncentered
DPO, omits Chikou, separates Ichimoku projections, delays VIDYA pivots and
computes TOS and Adaptive Harmonic Forecast at each decision point. Skew
uses isolated windows. Explicit `True` permits retrospective chart features.

## Index and dtype changes

* `calculate_stop_loss_take_profit` keeps the supplied labels in both modes.
  Its window includes the current candle and up to `lookback_period` preceding
  rows. Negative lookbacks raise `ValueError`.
* `get_min_max` retains the first Series index. Arrays still use positional
  output. Remove workarounds that replace timestamps with row numbers.
* Thermometer and TOS preserve separate rows when labels repeat. Ichimoku
  counts rows for shifts and uses distinct increasing labels for cadence.
  Supply `freq` for ambiguous timestamp spacing. Use pandas `D` for daily
  projection and `h` for hourly projection. Ichimoku also accepts `1d`.
  Keep exchange timeframes such as CCXT `1d` unchanged.
* Public candle functions convert nullable Float64 inputs to ordinary
  float64 with NaN. Existing missing-price and warm-up rules still apply.
  Duplicate labels do not imply that duplicate market candles are valid.

## Strategy rollout

Check explicit version assertions before installing 202612. Validate stored
strategies in a separate environment and retain 1.3.4 for historical runs.
Scope caches to one version, dataset, timeframe and parameter configuration.
Rebuild them after changing versions. See the [compatibility checks](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-correctness/index-compatibility.md).

See the [mode reference](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-api-consistency/README.md)
and [regression tests](../tests/test_backtest_options.py).
