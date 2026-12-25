# Historical availability

Compare every output at a series of cutoffs with the matching prefix of a
longer run. Also hold the prefix fixed and perturb only the suffix. Compare
values, missing positions, timestamps and signal flags. Mark the first time
the value is knowable separately from the bar where a chart displays it.
Repeat with nondefault windows, offsets, gaps and fill options.

| ID | Current observation | Required check |
| --- | --- | --- |
| 4.1 | Centered DPO uses floor(length/2) + 1 later bars, 11 at length 20. | Preserve both formulas. Test uncentered use and explicit lookahead controls against versioned references. |
| 4.2 | Chikou uses 25 future bars by default. Tenkan, Kijun and historical Senkou have different timing. | Check 25/26 against TradingView, trailing empty projection rows, five-minute through daily frequencies, weekends, explicit irregular spacing and joins without backfilling. |
| 4.3 | One regression and standard deviation cover the selected sample. | Keep that chart mode. Validate endpoint-only rolling results against independent truncated fits. |
| 4.4 | Five-bar fractals are calculated two bars after the extremum, yet the last two rows are skipped. | Verify Pine behavior, all divergence types, buy/sell dependencies and separate confirmation timing. |
| 4.5 | Pivots require the right-hand bars. Default delay is three. | Compare ties and asymmetric widths with TradingView. Preserve chart locations and evaluate separate confirmed outputs. |
| 4.6 | The last 100 bars are fitted together by default. Forward values and slope belong to the endpoint. | Validate forecast origin, last-row state, projected reversals and the separate forecast frame. Evaluate rolling endpoint fits. |
| 4.7 | EWM adjustment controls weighting and initialization. | Test prefixes for both weighting modes, independently verify seeds and correct misleading lookahead comments. |
| 4.8 | Both smoother modes use past lags. The fixed denominator attenuates early prices. | Verify source intent, normalized warm-up and false trend/reversal flags on flat input. |

A centered plot may be correct for its intended display. A backtest must only
consume it after its confirmation time. Document exclusions per output and
parameter set, including any negative offset or backward fill.
