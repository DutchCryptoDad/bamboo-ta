# Historical availability

The [availability tests](../../tests/test_indicator_availability.py) exercise
the direct indicators on deterministic data, including UTC five-minute bars.
Use the same closed candles at each decision point. Negative offsets, backward
fills and joins that pull later rows into history can invalidate these rules.

## 4.1 Detrended Price Oscillator

For length L, let k = floor(L / 2) + 1. Centered DPO at t subtracts the
average ending at t + k from the close at t. Keep this chart alignment or
delay its output by k bars. With `centered=False`, the subtracted average
ends at t - k. These are different formulas. Tests cover lengths 15 and 20
and perturb only prices beyond the decision bar.

## 4.2 Ichimoku

The displacement remains kijun - 1. Historical Senkou lines are delayed
midpoints. Tenkan and Kijun use trailing extrema. Exclude Chikou with
`include_chikou=False` for decisions because it displays a later close.
Join the historical frame only. Keep the forecast separate.

The projection contains exactly the displacement in rows, including zero
for kijun 1. A regular timestamp index supplies the frequency. For gaps, pass
the intended cadence explicitly, for example `freq="5min"`. Business days
are appropriate only for a business-day index or an explicit selection.
Regular integer indexes keep their stride. Offset and fill apply across the
span boundary. The tests compare the projection to subsequent historical
spans, including weekends, and check midpoint arithmetic independently.

## 4.3 TOS Standard Deviation All

One line and one price standard deviation describe the selected interval,
consistent with [StDevAll](https://toslc.thinkorswim.com/center/reference/thinkScript/Functions/Statistical/StDevAll).
A finite length only selects the last sample. For each decision, fit on
the prefix ending there and consume only its final row. Tests independently
compute the endpoint from centered coordinates, for full and trailing fits.

## 4.4 Double MACD X

The [Pine listing](https://forexr.com/pine-scripts/doble-macd-x-theonetrade)
compares the middle of five MACD values strictly with both neighbors on
each side. Its plotting offset moves markers back two bars. Bamboo TA
reports on the confirmation bar, including the final two rows. Other odd
widths are a Bamboo TA extension. Regular and hidden divergences compare
successive extrema of the same kind at their source prices. Entry flags
use crossings independently. Chart visibility switches do not alter data.

## 4.5 Volumatic VIDYA

The [published Pine listing](https://www.prorealcode.com/topic/could-you-pleases-covert-this-code-from-volumatic-variable-index-dynamic-aver/)
uses high for upper pivots and close for lower pivots. The last equal extreme
wins, following this [independent Pine comparison](https://stackoverflow.com/questions/64019553/how-pivothigh-and-pivotlow-function-work-on-tradingview-pinescript/72490168).
The chart flags remain on the original bar. For signals at offset zero use

```python
confirmed = result[["pivot_high", "pivot_low"]].shift(pivot_right_bars, fill_value=0)
```

Shift only these flags. Tests check asymmetric widths, equal prices and
zero-sided windows. Other outputs retain their original timing. These
source comparisons do not establish exact parity with a TradingView export.

## 4.6 Adaptive Harmonic Forecast

FIT and TREND are retrospective. At every cutoff, rerun using the trailing
fit window. Only the last row represents the state at that origin. The
separate future frame contains model evaluations, including projected
directions and reversals. Tests compare the two representations, the slope,
the projection index and fits using only the selected trailing sample.
No future observed prices are required. No forecast accuracy is claimed.

## 4.7 Relative Strength Index

The existing adjusted exponential weights decay with the age of each valid
difference. Missing deltas receive no weight. This differs from both a
first-value recursive seed and an arithmetic-mean Wilder seed. Tests use
explicit weighted sums with gaps and check flat, rising and falling inputs.
Both adjusted RSI and recursive RMA pass the future perturbation check.
The accessor's drift argument is tracked separately in 4.11.

## 4.8 Nadaraya-Watson

Both modes are trailing. The compatibility flag selects a growing divisor
or the full weight sum. The latter attenuates warm-up prices. Retain the
existing numerical series but wait for two complete windows before comparing
levels in fixed-divisor mode. Ignore rounding noise and reset reversal state
across gaps. Tests include independent weighted sums, missing data and flat
prices. These modes do not implement a two-sided historical redraw.

## Baseline review

Against dev revision b3e3942, six of 721 same-environment hashes changed.
Only Ichimoku and Volumatic VIDYA changed on the default fixture, across all
three interfaces. Historical Ichimoku values and all 25 populated projected
span pairs matched exactly. The projection index and row count changed.
Only 40 pivot_low entries changed for VIDYA. Keep unrelated reference entries
unchanged. The default fixture misses the final-bar fractal defect, unequal
fractal widths and constant-price warm-up failures, so run the focused tests
as well as the hash comparison.

## Additional historical check

On the first 850 January 2024 Binance spot BTC/USDT five-minute candles,
cutoffs at 520, 650 and 800 rows reproduced the causal outputs above.
The comparison used both truncated runs and longer runs with the future
prices perturbed. It used delayed VIDYA markers, excluded Chikou and checked
both uncentered and delayed centered DPO. The 25 projected Ichimoku rows
matched later historical spans. For TOS and the harmonic model the last
rows matched independent calls on just the selected 50-bar input. These
checks measure availability, not strategy performance.
