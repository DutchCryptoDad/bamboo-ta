# Bamboo TA — Pine Script Indicator Expansion 001

Five candle-close functions with 15 outputs. The two configurations of each
function reached **V3** on both the 320-bar wave and 1,500 bundled BTC/USDT
daily bars. These results cover the Python API. Native TradingView exports
(V4) and strategy replay (V5) remain separate work.

## Use the indicators

Supply a DataFrame named `df` with aligned open, high, low, close and volume
columns in chronological order. Each call returns a separate DataFrame.
Use a prefix when combining studies with overlapping labels.

```python
import bamboo_ta as bta

rank = bta.atr_percentile_rank(df.high, df.low, df.close, lookahead=False)
stops = df.bta.chandelier_exit(period=22, mult=3.0, lookahead=False)
flow = df.bta.cumulative_volume_delta(length=14, lookahead=False)
bands = df.bta.bollinger_bands_percent_b(length=20, mult=2.0, lookahead=False)
ratio = df.bta.schwager_volatility_ratio(period=13, threshold=0.6, lookahead=False)

pipeline = bta.IndicatorPipeline(lookahead=False)
pipeline.add("chandelier_exit", prefix="slow")
pipeline.add("chandelier_exit", period=7, mult=1.5, prefix="fast")
features = pipeline.run(df.copy(), show_progress=False)
```

| Function | Parameters in order | Defaults | Alternate | First candle at defaults |
| --- | --- | --- | --- | --- |
| atr_percentile_rank | atr_length, lookback, ema_length, extreme | 10, 50, 20, 10 | 5, 17, 7, 20 | 51 |
| chandelier_exit | period, mult | 22, 3 | 7, 1.5 | 22 |
| cumulative_volume_delta | length | 14 | 5 | 1 with nonzero range |
| bollinger_bands_percent_b | length, mult | 20, 2 | 8, 1.25 | 20 |
| schwager_volatility_ratio | period, threshold | 13, 0.6 | 7, 0.4 | 14 for the ratio, 15 for a crossing |

- `atr_rank` counts previous ATRs at or below today's value. The denominator
  stays fixed through ATR warm-up. `atr_rank_ema` starts with the first rank.
  `atr_rank_low` and `atr_rank_high` retain the value only strictly outside
  the cutoffs. A rank of zero is a valid observation.
- `ce_long` and `ce_short` are rolling extremes adjusted by SMA-seeded Wilder
  ATR. Both can move in either direction. No trend switching or ratchet is applied.
- `cvd_buy` and `cvd_sell` estimate volume from body and wick proportions.
  `cvd_strength` smooths the larger side. `cvd` is the difference of the
  two EMAs. This OHLCV estimate cannot identify actual aggressor trades.
- `bb_percent_b` places the middle band at 5 and the upper band at 10.
  `bb_width` is ten times the relative width. Zero denominators yield NaN.
- `schwager_ratio` includes the close just before the trailing window in
  the denominator. `buy_signal` requires a cross up and a close above the
  five-bar low. `sell_signal` requires a cross down below the five-bar high.
  Both are binary and zero during warm-up.

## Review record

| Phase | Result |
| --- | --- |
| A | [Five pinned archive IDs, revisions, public credits and SHA-256 digests](sources.json). |
| B | All five archive records and source headers identify MPL-2.0. Independent Python calculations. Original Pine and generated drafts stay local. |
| C | Compared existing ATR, percentile rank, volatility exits, price-volume stochastic divergence, Bollinger and width expansion functions. Each new output set has a distinct contract. |
| D | Reviewed input bounds, seeds, missing data, output scale and availability against each source. |
| E | Converted all five pinned defaults locally. The automatic candidates reached V1. |
| F | Reviewed numeric plots and signals. Excluded colors, backgrounds, fills and chart settings. See the rank finding below. |
| G | Used bounded window blocks for ranks, vectorized ranges and rolling operations, and shared Wilder smoothing. |
| H | V1 covers input alignment, nullable and duplicate indexes, non-mutation, prefix reruns and future changes. |
| I | V2 uses a [separate scalar implementation](../../tools/expansion_reference.py) with full history. |
| J | V3 uses a [manual PyneCore study](../automated-pine-script-validation/pyne_expansion_001.py) in a separate interpreter. |
| K | Both settings above passed on both datasets. All 20 comparisons include every output, exact missing positions and discrete events. |
| L | Local median accessor times in table order were 1.37, 0.97, 1.07, 0.71 and 1.34 ms. Five groups of ten calls on 5,000 rows of repeated BTC history, Python 3.14, pandas 3.1.2. These are descriptive measurements. |
| M | Registered category and package exports, accessor and pipeline bindings, repeated calls, generated stubs and examples. |
| N | Compared after each addition. Retained all 724 previous output hashes and reference entries. Added 15 hashes and appended three ATR inventory entries. |
| O | [Regression tests](../../tests/test_expansion_001.py), executable examples, [API reference](../../documentation/indicators.md) and reproduction commands below. |

### Rank finding

The local compiler's generic percentrank draft requires a complete window
of finite prior values. With ATR(10) its first rank appears on candle 60.
The independent study using PyneCore's built-in percentrank and the scalar
reference both start on candle 51, counting unseeded prior ATRs only in
the denominator. This changes the initial EMA as well. The public function
follows the two independent checks. The draft stays outside the package.
For native confirmation export full initial history including candles 51–60
and all four plots with the settings above. Keep this compiler issue open
until native evidence settles the missing-history rule.

## Repeat the checks

Use the development environment and the [isolated PyneCore installation](../../documentation/validation_levels.md#reproduce-the-v3-analytical-pilot).
Set ARCHIVE to the path of the local SQLite database. The archive option
verifies the exact source hashes read-only. Omit it for a fixture-only rerun.

```bash
python tools/indicator_baselines.py compare
python -m pytest -q tests/test_expansion_001.py
python tools/validate_expansion_001.py --archive "$ARCHIVE"
```

The last command prints a unique local directory. Set `run` to that directory.
Inspect the individual HTML reports and the combined levels in each market
folder. Append `_alt` to a name for the alternate configuration.

```bash
for market in wave btc; do
  for case in "$run/$market"/*/; do
    python tools/validation_levels.py "$case/formula/manifest.json" \
      "$case/engine/manifest.json" --require V3 || exit 1
  done
done
```

The initial review compared 48,394 finite values per reference. Maximum
absolute error was below 3.3e-10. No value needed the four-decimal exception.
Regression remains at absolute 1e-9, relative zero, with exact output hashes.
