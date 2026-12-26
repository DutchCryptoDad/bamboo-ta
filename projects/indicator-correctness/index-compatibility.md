# Index compatibility

The contract for both utilities is one output row per input row in input order.
Each label, including a duplicate, retains its original position. Neither function
may mutate the caller's frame. Array inputs are positional.

## Reproduction and evidence

[The 17 tests](../../tests/test_utility_index_contracts.py) use 850 bundled
daily candles under seven label arrangements and hand-worked examples. They
cover a RangeIndex, naive and UTC timestamps, gapped and reversed integers,
duplicate integers and text. Timestamps are alternative labels for the same
observations. They do not resample the daily candles.

Against `f5b509c`, 15 failed and 2 passed on each of pandas 2.3.3 and 3.1.2.
With the fixes all 17 pass on both. The reviewed default calls for these
DataFrame utilities use a synthetic RangeIndex, so the existing 721 hashes
remain unchanged. A separate check used the first 850 January 2024 Binance
BTC/USDT five-minute candles. Each corrected UTC result was exactly equal to
the pre-fix RangeIndex result after relabeling, including NaNs and dtypes.

## 4.9 Pump Dump Protection

The rolling gain/loss inputs now carry the original index. Previously assigning
an integer-indexed RSI to timestamps produced zero valid values. The corrected
14-row RSI has 837 valid values on the historical sample. The first change
counts as zero. A zero gain and loss sum yields NaN. This is a simple rolling
calculation, so substituting the library's exponential RSI would change values.
The legacy percentage column is a ratio. Only that ratio triggers the warning.

## 4.10 Populate LELEDC Major Minor

Previously timestamp input could expand 850 rows to 1,699 on pandas 2.3.3 or
raise KeyError on pandas 3.1.2. Reads and writes now use positions. The index
is attached when building the output. Each counter starts immediately. A
signal requires its full window of prior bars, excluding the current bar.
This explicitly prevents a negative slice start from making signals on short
prefixes depend on the total input length. It can change early signals on
short histories that previously used a partial window. Major states persist.
Minor events last one bar.

## 202612 compatibility screen

[Registry tests](../../tests/test_index_regression.py) run 251 public candle
functions on 1,200 deterministic OHLCV rows. The other 16 functions perform
reductions, filtering or shape changes. Each trial preserves history labels.
The nullable trial uses repeated labels and compares all historical values
exactly with ordinary float64 on those same labels.

| Trial | Earlier dev calls completed | After corrections |
| --- | ---: | ---: |
| UTC timestamps | 250 | 251 |
| Repeated integer labels | 248 | 251 |
| Nullable Float64 | 220 | 251 |

The old success counts include calls that lost labels. Stop-loss windows now
use row positions and preserve labels. Get Min Max keeps the first Series
index. Thermometer compares rows directly and TOS writes the fitted suffix
by position. Ichimoku infers spacing from distinct timestamps, extends the
cloud by row count and accepts an explicit cadence for gaps. It still rejects
decreasing axes and ambiguous spacing without a usable frequency.

Public candle inputs use ordinary float64 for nullable Float64 price data.
Tests cover complete candles and a separate missing-value example. Results
do not establish support for arbitrary missing data, duplicate column names
or every possible index order.

## Dependency verification

| Python | NumPy | pandas | SciPy |
| --- | --- | --- | --- |
| 3.13 | 2.1.0 | 2.2.3 | 1.14.1 |
| 3.14 | 2.3.3 | 2.3.3 | 1.16.3 |
| 3.14 | 2.5.5 | 3.1.2 | 1.18.1 |

Use `python -m pytest -q` in each environment and `./release-check.sh`
in the release environment. The latest environment also exercised CCXT
4.5.99 through the optional downloader with two offline OHLCV pages. Live
exchange access is outside this check. Use `D` and `h` in pandas date ranges
and preserve exchange-specific strings in download requests.
