# Popular TradingView Indicators

First implementation: Squeeze Momentum. Next candidates are Fibonacci
Bollinger Bands (18305), support and resistance channels (18846), high-volume
boxes (53547), breakout probability (3533), and multi-indicator divergence
(22617). Check original revisions and permission before implementation.
[Project index](../README.md#implementation-projects-on-dev)

## Squeeze Momentum

[LazyBear's public study](https://www.tradingview.com/script/nqQ1DT5a-Squeeze-Momentum-Indicator-LazyBear/)
and the corrected September 29, 2014 revision informed this calculation.
Archive 56992 is a Pine v6 adaptation, recorded as MPL-2.0 with SHA-256
`132f2ebe1a664a85819c2d72e31c38461218bfccf44fd563b84a430cfa6ae608`.
The Python function and numeric test plots are independent implementations.
The archive source is not bundled. No external TA package is required.

```python
import bamboo_ta as bta

result = bta.squeeze_momentum(df.high, df.low, df.close)
fast = df.bta.squeeze_momentum(kc_length=12, prefix="fast", lookahead=False)
```

With defaults the Bollinger bands use 20 closes and two population standard
deviations. Keltner channels use a 20-close SMA and 1.5 times the simple
mean of 20 true ranges. The first true range requires a previous close.
The first complete comparison is candle 21, or 20 with use_true_range=False.
Earlier rows are neutral. Equality and partial overlap are also neutral.
The three flags squeeze_on, squeeze_off and squeeze_neutral are mutually
exclusive before offset and fill. A state can persist for multiple candles.

The histogram sqzmom fits the last 20 close deviations from the average
of the rolling high-low midpoint and rolling close mean. Its first fitted
endpoint is available on candle 39. There is no future shift. Color is a
display choice. For older scripts using one multiplier for both widths,
set bb_mult and kc_mult to the same value and document that choice.

## Evidence and TradingView export

- Mathematical checks use scalar ranges, population deviation and an
  independent least-squares fit for two parameter sets. States are exact.
- Regression checks include direct, accessor and pipeline results. The
  legacy TTM Squeeze and Pro remain separate functions.
- PineTS 0.13.2 on 1,200 deterministic OHLCV rows matched all states and
  1,162 available histogram values within the external budget. Maximum
  error was below 7.15e-11. Its built-in true range used high minus low
  on row zero, changing the first state on candle 20. The validation script
  explicitly requires a previous close. Eight timing probes passed.
  This alternative runtime does not establish native TradingView parity.

Two further PineTS replays used the OHLCV columns of the original exports.
Their charts did not contain LazyBear outputs. The last bar was dropped.

| Input | Bars | Numeric pairs | Maximum absolute error | State mismatches |
|---|---:|---:|---:|---:|
| Daily BTCUSD | 2,584 | 2,546 | 6.01e-11 or less | 0 |
| Four-hour BTCUSDC perpetual | 299 | 261 | 5.92e-11 or less | 0 |

All 16 additional timing probes passed. Numeric precision remains unconfirmed
in the reports. The only neutral states in these samples were during warm-up.
Tests separately cover equality with a flat price.

For native confirmation add the [validation plots](squeeze_momentum.pine)
in TradingView's Pine Editor to standard candles. Also add the original
LazyBear study for visual comparison. Use default inputs, one Volume column,
a continuous interval and full export precision. Save chart data as CSV
with time, OHLCV and all four LB_ plots. Record the symbol, interval, script
revision, settings and timezone. Prefer 500 or more closed candles with a
mix of channel states. The comparison preserves initial discrepancies if
TradingView used additional unseen history. Never use a zero-line color as
a numeric state. Inspect missing states and unknown precision separately.

```bash
study=projects/pine-script-indicator-expansion/popular-tradingview-indicators
python tools/validate_tradingview.py "$CSV" --interval 4h --drop-last --profile external --config "$study/squeeze_momentum.json"
```

Replace 4h with the actual interval. Omit --drop-last only for an already
closed final bar. The [mapping](squeeze_momentum.json) checks the numeric
plots. A separate export or extra mapping of the original histogram is
needed to claim parity with that specific chart revision.
