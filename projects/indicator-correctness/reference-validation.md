# Reference checks

## Scope and sample

These are local observations using the first 850 Binance spot BTC/USDT
five-minute bars of January 2024 in chronological order. Compare a RangeIndex
with a UTC DatetimeIndex built from open times. Use absolute tolerance
`1e-9`, zero relative tolerance and identical NaN placement. Record package
versions and backend selection before drawing conclusions. Run pandas-ta
variants in separate processes because they share import or accessor names.
These optional comparison packages are outside the Bamboo TA dependencies.

## Direct counterpart for 4.10

[Legendary TA](https://github.com/just-nilux/legendary_ta/blob/main/legendary_ta.py)
contains the same named helper. The tested function text, from its definition
through the return line including final newline, had SHA-256
`f1e270fb8d03ef4041de4afcc7581217b3dd517372481d9b7d0bc22f0762b1aa`.
This identifies the tested source without assuming where Bamboo TA came from.

Call the helper on a fresh copy with constant arrays of 6 and 5, and lengths
30 and 5. Compare the two signal columns. The RangeIndex outputs matched
exactly on pandas 2.3.3 and 3.1.2. The reference raised KeyError on timestamps
in both environments. Integer scalar reads and label-based writes are mixed.
The repaired Bamboo TA implementation produced exactly 850 rows with the same
values on both indexes. The original source also uses negative slice starts
during warm-up. Bamboo TA now explicitly requires full prior windows.

## Component comparison for 4.9

No identical packaged Pump Dump Protection function was found in the
libraries below. A [community Freqtrade strategy](https://freqle.org/strategy/df5f0ee3a8a5d8cc)
uses a volume-only flag too, but its volume windows and shifts differ.
Do not infer direct numerical equivalence or authorship.

Reconstruct the five columns using each implementation's simple moving
average on the UTC sample. Use full windows and the following procedure.

1. Split close differences into positive gains and absolute losses. Set the
   initial change to zero. Use the ratio of their 14-row simple means to
   compute RSI as `100 - 100 / (1 + ratio)`.
2. Compute the 4- and 48-row volume means and divide short by long.
3. Set the warning to -1 above 5 and to zero otherwise. Compare all columns
   against Bamboo TA. Test threshold crossings separately with the small
   hand-worked case in the repository.

All six reconstructions agreed on all five columns under pandas 3.0.6.

| Source | SMA used |
| --- | --- |
| [TA-Lib Python](https://github.com/TA-Lib/ta-lib-python) 0.8.2 | `talib.SMA` with Series input |
| [pandas-ta](https://pypi.org/project/pandas-ta/0.4.71b0/) 0.4.71b0 | `sma` with `talib=False` |
| [Freqtrade's ft-pandas-ta](https://github.com/freqtrade/pandas-ta) 0.3.16 | `sma` with `talib=False` |
| [pandas-ta-classic](https://pypi.org/project/pandas-ta-classic/0.9.0/) 0.9.0 | `sma` with `talib=False` |
| [technical](https://github.com/freqtrade/technical) 1.7.0 in Freqtrade 2026.10 | `qtpylib.sma` with `min_periods=window` |
| [ta](https://github.com/bukosabino/ta) 0.11.0 | `ta.trend.sma_indicator` |

## Other findings for follow-up

| Check | Observed behavior on this sample |
| --- | --- |
| DPO (20) | All three pandas-ta variants matched both explicit Bamboo TA modes. Only ft-pandas-ta and Classic switched to uncentered when passed `lookahead=False`. In 0.4.71b0 use `centered=False` explicitly. |
| Ichimoku | pandas-ta 0.4.71b0 and [technical](https://github.com/freqtrade/technical/blob/main/technical/indicators/indicators.py) used 25 bars for Chikou. The Freqtrade pandas-ta fork and Classic used 26. The three pandas-ta variants projected the first row one day later on five-minute data. Classic requires `append_span=True` to expose those rows. |
| TOS | All three pandas-ta variants matched Bamboo TA on the full sample. This agreement does not make full-history regressions causal. |
| Standard RSI (14) | The native ft-pandas-ta path matched Bamboo TA. Native Classic matched TA-Lib. Native pandas-ta 0.4.71b0 used a different warm-up. The tested RSI implementations retained UTC labels. |
| RSI drift and append | Native RSI accessors responded to drift 1 versus 5 in all three packages. With TA-Lib installed, defaults in ft-pandas-ta and pandas-ta 0.4.71b0 returned identical results for both drifts. All three overwrote an existing RSI column with append enabled. |
| QTPyLib RSI | Changing only zero-based close position 15 by +1,000 changed all 15 preceding outputs with window 14. The [seed](https://github.com/freqtrade/technical/blob/main/technical/vendor/qtpylib/indicators.py) uses early differences to fill the first rows. Do not treat those rows as historically available. |

These are version-specific checks. They do not prove TradingView parity or
establish whether any third-party implementation has since changed.
