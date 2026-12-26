# Historical compatibility for 202612

This check compares the 1.3.4 source at `550b331` with the candidate code
now released on GitHub as `202612`. The calendar version change preserves
the indicator implementations. See the [migration guide](migration_202612.md) for API
changes and the [baseline procedure](indicator_baselines.md) for permanent
regression checks.

## Scope

The strategy catalog contained Ichimoku rules. No saved strategy files
in the checked set called any of the four functions directly. The Ichimoku
test reconstructed catalog combinations from the signal registry. The other
three indicators used explicit diagnostic rules. These probes cannot predict
the outcome of a strategy with different parameters, filters or trade management.

Both runs used BTC/USDT daily candles. The longer Binance series covered
2017-08-17 through 2026-12-18 UTC inclusive (3,411 rows). The bundled
sample covered 2022-07-05 through 2026-08-12 UTC inclusive (1,500 rows).
Both histories had consecutive timestamps, positive volume and no missing
values. Their dates overlap. Each run started with an empty position and
fresh indicator state. No results were combined across histories.

Signals used the close of each daily candle. The same offline C simulator
executed both versions with the next candle available for entry, long and
short enabled, 10,000 starting capital, 1,000 stake and 0.15% fee per side.
The comparison covered the four signal flags and complete ordered trade
records. It measures version compatibility only.

## Results

| Rule | 1,500 candles, old → candidate trades | 3,411 candles, old → candidate trades |
| --- | ---: | ---: |
| Ichimoku catalog combinations, summed | 43,949 → 43,949 | 94,428 → 94,428 |
| Close crossing the current polynomial fit | 235 → 235 | 589 → 589 |
| Confirmed VIDYA pivots | 232 → 256 | 512 → 543 |
| Double MACD X confirmed fractals | 246 → 246 | 576 → 576 |
| Double MACD X buy and sell flags | 33 → 33 | 74 → 74 |

* **Ichimoku** used 9, 26 and 52 with Chikou disabled. The two visible
  spans determined the previous cloud boundaries and midpoint. Crossings
  of the boundaries supplied entries and crossings of the midpoint supplied
  exits. Entries also required matching volume and momentum flags. Either
  a cloud or momentum exit was sufficient. All 1,914 combinations matched
  on both histories. Of those, 1,782 and 1,877 respectively produced trades.
  The separate projection changed from 26 rows to 25.
* **Polynomial Regression Clustering** used the default current cluster fit.
  A close crossing above it entered long and exited short, and vice versa.
  Both trade logs matched. The maximum absolute change across all fit
  columns was about 0.46618. Other threshold rules can still differ.
* **Volumatic VIDYA** used low pivots for long entry and short exit, and
  high pivots for the reverse. Both chart outputs were shifted three rows
  to confirmation. The changed pivot rules altered signals on 180 and 415
  rows respectively. Both trade logs changed. With `lookahead=False` the
  library already applies this delay.
* **Double MACD X** used confirmed bottoms for long entry and short exit,
  and tops for the reverse. Each sample gained one confirmation. On the
  shorter sample the confirmation on 2026-08-11 changed only the final
  exit classification from forced closure to signal exit. The exit candle,
  price, fees and net result matched. The extra confirmation on 2026-12-18
  in the longer history fell on the final candle, with no following open.
  The ordinary buy and sell signal test matched on both histories.

Keep a separate 1.3.4 environment for reproducing historical runs. Rebuild
cached features under the candidate version and compare exact signal dates
and trade records before accepting an upgrade. Check version guards in
strategy templates, notebooks and generated modules.
