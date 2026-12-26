# Indicator API consistency and backtest safety

Development project on `dev`. The table records the 19 implementation decisions.
The [executable contracts](../../tests/test_backtest_options.py) cover the public
API, both pipeline execution modes and the information available at candle close.

## Choosing a mode

| Call | Availability | Output options |
| --- | --- | --- |
| Omit `lookahead` or pass `None` | Historical behavior | Existing naming, shifts and fill conventions |
| `lookahead=False` | Closed-candle calculations | One shift, then fill, then prefix |
| `lookahead=True` | Chart features permitted | Same uniform output options |

A closed candle includes its own closing price. A strategy that trades earlier
must delay its inputs. Pass candles in chronological order. Supplying an input
column that already contains future information can invalidate any backtest.

```python
import bamboo_ta as bta

rsi = bta.relative_strength_index(df["close"], length=14, lookahead=False)
features = bta.IndicatorPipeline(lookahead=False)
features.add("relative_strength_index", period=14, prefix="daily")
features.add("ichimoku_cloud", tenkan=9, kijun=26)
features.add("tos_standard_deviation_all", length=60)
out = features.run(df, show_progress=False)
assert "daily_RSI_14" in out and "ICS_26" not in out
```

A configured pipeline rejects conflicting per-indicator policies. An unconfigured
pipeline accepts a separate mode for each indicator. Each route keeps the
original function's input requirements. For example, some helpers need an
explicit DataFrame, threshold, signal or pair of series.

## Delivery register

| ID | Delivered behavior | Verification |
| --- | --- | --- |
| 1.1 | One shift in both explicit modes for Center of Gravity, Chande Forecast Oscillator, Commodity Channel Index and Coppock Curve | Compare offset 2 with a two-row shift |
| 1.2 | Apply filling once after shifting in both explicit modes | Check numeric, boolean and forward fills |
| 1.3 | Common fill rules across candle outputs | Exercise all registered candle functions |
| 1.4 | Add prefix to RSI and Williams %R and output options to 18 row-producing helpers | Check every result label |
| 1.5 | Forward prefix and policy from all explicit accessors | Positive and rejected calls |
| 1.6 | Insert an underscore unless the supplied prefix ends with one | Check existing and new labels |
| 2.1 | Accept length as an additional spelling on 23 reviewed functions | Compare both spellings and reject conflicts |
| 2.2 | Preserve positional binding, original names and defaults | Baseline, signature and hash checks |
| 2.3 | Protect Ichimoku, Stochastic RSI and PMAX parameters | Independent period tests |
| 2.4 | Preserve SMA and EMA route defaults | Compare equal explicit lengths |
| 3.1 | Keyword-only lookahead on 251 candle functions | Check signatures through the registry |
| 3.2 | Five availability corrections described below | Compare historical prefixes, endpoint values and pivot dates |
| 3.3 | Central pipeline policy | Sequential and multiprocessing parity |
| 3.4 | Reject negative offsets, backward filling and conflicting modes | Direct and pipeline rejection tests |
| 3.5 | Compute safe skew from each isolated window | Compare a window-local reference and perturb later observations |
| 4.1 | Permanent future-data perturbation and truncation tests | All 251 candle functions |
| 4.2 | Permanent parameter and route tests | Direct, accessor, pipeline, type checking and README examples |
| 4.3 | Rules for new functions | [Development guide](../../documentation/indicator_development.md) |
| 4.4 | Public signatures, generated docs, type stubs and migration examples | Docstring, example, stub and wheel checks |

## Migration details

* The four oscillators retain historical two-stage behavior **only for legacy
  calls**. An existing `offset=2` shifts by four bars there. Specify
  `lookahead=False` for exactly two bars in a backtest. The compatibility
  helper isolates the original boolean and string fill edge cases.
* Uniform mode preserves warm-up gaps for `None` or `False`. Use `True`
  for numeric zero or an empty string on text outputs, a number for a fixed
  fill, or `"ffill"` for forward fill. Only chart mode permits `"bfill"`.
  Choose unique prefixes when variants share output labels. A pipeline alias
  changes the assembled column name and leaves the raw result intact.
* The 267 registered names include 16 exclusions. The three calendar filters
  sometimes return all input rows but select observations by date. They join
  the other filters, scalar helpers, arrays, aggregates and non-candle results
  in [NON_CANDLE](../../bamboo_ta/_options.py). No shift or timing contract is
  implied for these results.
* `LENGTH_ALIASES` in the same file lists the 13 period and 10 window aliases.
  Use a single spelling per call. RSI accepts either spelling on all three
  routes. Standard deviation still requires a period or its length alias.
  SMA and EMA default to 21 directly and in pipelines. The explicit accessors
  keep 20 and 12 respectively. Supply the same length for identical results.
* Keep `tenkan=9`, `kijun=26` and `senkou=52`. Stochastic RSI computes RSI
  over `length_rsi=14`, then the RSI min/max over `length_stoch=14`.
  PMAX uses period for ATR and length for the moving average.

## Availability at the decision candle

| Function | Behavior with lookahead=False |
| --- | --- |
| Detrended Price Oscillator | Select the existing centered=False formula. It differs from delaying the centered chart line. |
| Ichimoku Cloud | Exclude Chikou. Preserve the separate projection table. Only historical rows enter the pipeline. |
| TOS Standard Deviation All | Fit through each row, keeping only the regression endpoint and its bands. Use expanding history or the trailing length. The first row is undefined. |
| Adaptive Harmonic Forecast | Fit each complete trailing window and date every forecast horizon at its origin. A separate future-indexed forecast is rejected. |
| Volumatic VIDYA | Release both pivot flags on confirmation after pivot_right_bars candles. Other values keep their original dates. |
| Skew | Isolate each window from whole-array floating-point centering. Small numerical differences from the legacy pandas calculation are possible. |

The endpoint fits and isolated skew calculations cost more than drawing a
single retrospective chart. Test performance on the intended history length.
Strict increasing/decreasing with multiple comparisons and drift above one
can generate negative internal shifts. The safe policy rejects this combination.

## Reproduction and limits

Run the [baseline workflow](../../documentation/indicator_baselines.md) and
`python -m pytest -q tests/test_backtest_options.py`. The reference corpus
contains 267 direct, 227 accessor and 227 pipeline calculations. Numeric
comparisons use absolute tolerance `1e-9` and relative tolerance zero.
Hashes compare runs in the same environment. The manifest update changes
only signatures and parameter metadata. The calculation corpus remains intact.

The time tests compare the first 1,050 candles with a full 1,200-candle run
and with a modified future. Scalar thresholds are fixed across runs. Focused
tests also compare shorter histories, model endpoints and delayed pivot flags.
These checks cover the tested inputs and options. They cannot certify every
dataset, parameter combination or trading strategy.

## Local validation record

* **Legacy** — all 721 comparisons passed at absolute tolerance 1e-9 and
  zero relative tolerance. All 721 SHA-256 results matched the pre-edit
  snapshot exactly. The stored result hashes, numeric corpus and tolerances
  were preserved. The 252 signature updates include the 251 candle names
  and the additional length alias for exhaustion_candles.
* **Chart mode** — all 251 direct default calculations matched the pre-edit
  hashes. **Backtest mode** — 245 matched exactly. The isolated skew calculation
  changed by at most 1.23e-12 in absolute terms on the reference data.
  The five availability corrections in the table change historical values,
  columns or warm-up positions by design. They have separate endpoint and
  timing tests. The legacy baseline remains the reference for original calls.
* **Route parity** — 226 candle functions covered by the baseline route tests
  produced identical direct, accessor and pipeline hashes in each explicit
  mode with matching parameters. The remaining covered name, volume_profile,
  produces an aggregate. SMA and EMA were called with length 21 on all routes.
* **Environments** — 995 tests and 1,094 subtests passed under both pandas
  2.3.3 and 3.1.2 with Python 3.14. The example validator executed 265 blocks
  and 900 numbered examples. The HTML exporter ran 908 methods without errors.
