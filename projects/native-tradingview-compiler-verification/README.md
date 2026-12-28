# Bamboo TA — Native TradingView Compiler Verification

The local compiler and PineTS can agree and still differ from TradingView.
This project checks closed bars against a separate native export. It never
submits source, logs into a service or executes code from a CSV. The
[verification framework](../pine-compiler-verification-framework/README.md#reviewed-outcome)
documents the original 81 discrepancies. Raw data and reports stay in
the ignored local directory. These development tools are outside the wheel.

## Export checklist

Use standard candles on a continuously traded symbol such as BINANCE:BTCUSDT
with at least 1,001 loaded bars. Remove all studies including Volume. Each
script includes volume. Use a fresh chart or reload before exporting.
Open one file at a time in the TradingView Pine Editor, add it privately
to the chart and leave the settings unchanged. Use Download chart data,
include indicator values and select Unix timestamps. Save each CSV under
the corresponding script name. No other market download is needed.

| File | Suggested chart | Scope |
|---|---|---|
| [market14.pine](pine/market14.pine) | 1D | 48 outputs, including MACD 12/26/9, KC, both true ranges, plus two Squeeze state flags |
| [market5.pine](pine/market5.pine) | 4h | Alternative length, warm-up, math, pivots, crosses and channels |
| [gaps.pine](pine/gaps.pine) | 1D | Repeating eight-bar series with two missing observations, length 3 |
| [synthetic.pine](pine/synthetic.pine) | 1D | Ramps, flat windows, jumps, oscillation and MACD |
| [events.pine](pine/events.pine) | 1D | Equality, tied pivots, retained state, crosses and history |
| [future.pine](pine/future.pine) | 1D | Variance, both percentile variants, valuewhen and barssince |

The importer checks the script marker, plot set, timestamps, cadence,
bar index, confirmed bars and synthetic input. It uses the first 1,000
closed bars from index zero and excludes at least one final bar.
An extra precision plot checks whether the export retained a known
constant to 12 decimal places. This control cannot authenticate a CSV or
prove the precision of every other column. Verify the chart, version,
data source and actual precision separately. Keep the unmodified exports.

## Repeat locally

Use a development interpreter with dependencies already installed. Set
CSV to the directory containing the exports. Use the actual exchange,
symbol and timeframe for each file. Omit unavailable --ingest entries.
Run without --ingest to replay the database and offline controls.

```bash
review=$(mktemp -d)
python tools/indicator_baselines.py compare --write-hashes "$review/before.json"
python tools/native_tradingview.py --hashes "$review/before.json" \
  --ingest market14 BINANCE:BTCUSDT 1D "$CSV/market14.csv" \
  --ingest market5 BINANCE:BTCUSDT 4h "$CSV/market5.csv" \
  --ingest gaps BINANCE:BTCUSDT 1D "$CSV/gaps.csv" \
  --ingest synthetic BINANCE:BTCUSDT 1D "$CSV/synthetic.csv" \
  --ingest future BINANCE:BTCUSDT 1D "$CSV/future.csv" \
  --ingest events BINANCE:BTCUSDT 1D "$CSV/events.csv"
python -m pytest -q tests/test_native_tradingview.py
python tools/indicator_baselines.py compare --check-hashes "$review/before.json"
```

Open index.html in the printed audit directory. The corresponding
report.json includes full comparisons, source and export hashes, first
differences, precision and timing. SQLite stores original CSV bytes keyed
by SHA-256. The importer rejects inconsistent metadata or modified bytes.
Save the database privately when migrating environments. A script change
requires a separately reviewed reference set. The optional local PineTS
runtime is version checked and receives supplied candles only.

For historical diagnostics run the following separately. Set ARCHIVE to
the read-only database and FRAMEWORK to the report.json printed by the
[verification framework](../pine-compiler-verification-framework/README.md).
DAILY is the previous CRYPTO:BTCUSD daily export with date labels, EMA,
RSI, ATR and all three MACD plots. Both arguments are optional.
Set PREVIOUS to a matching [private trial snapshot](../local-pine-script-compiler/README.md#compare-a-future-compiler).

```bash
python tools/verify_pine_compiler.py --archive "$ARCHIVE" --hashes "$review/before.json"
python tools/native_tradingview.py --framework "$FRAMEWORK" --daily "$DAILY" --hashes "$review/before.json"
python tools/native_pine_trial.py --archive "$ARCHIVE" --previous "$PREVIOUS" --workers 8 --hashes "$review/before.json"
```

The first framework register is retained locally. A new --framework
argument selects that run for the current audit. The archive comparison
requires matching IDs, revisions and source hashes. It exercises the
compiler on three fixtures and preserves earlier reports separately.

## Interpretation

Choose the evidence profile before inspecting outputs. The compiler tests
existing contracts with exact events and missing positions. Numerical
external checks use absolute 1e-8 plus relative 1e-10. The initial
four-decimal concession for new indicators does not apply to these
existing calculations. Regression and independent formula budgets remain
absolute 1e-9 and relative zero. Keep the original SHA-256 snapshot.

| Decision | Meaning |
|---|---|
| BOTH_MATCH | Both local engines agree with this native output |
| PINETS_DIFF | Only PineTS differs from the native reference |
| COMPILER_DIFF | The compiler differs. Inspect the other engine and reference before changing a formula |
| BOTH_DIFFER | Both differ from the native reference |
| COMPILER_MATCH | Compiler agrees but PineTS evidence is incomplete |
| OPEN | Missing reference, no overlap, insufficient precision or no transition |

A completed audit exits 2 for a compiler or timing failure, 1 for
pending supported cases and 0 for agreement on the tested supported
cases. Check report creation because input errors also exit nonzero.
A matching test on new candles supplies related evidence only. Historical
rows stay open pending a replay of their exact inputs or separate manual
adjudication. PineTS discrepancies remain visible. Review per-output
evidence and decision boundaries before promoting any change.

## Current coverage

The [v4 handoff](../local-pine-script-compiler/V4.md) records the current
51,944-script comparison. All six complete native exports matched their
supported cases. The original two market exports remain incomplete. The
local database and original historical findings are private reference
inputs. The same-context request.security operation has no native probe.

An earlier daily chart supplied 2,584 usable rows after excluding the
last candle. Using inferred settings, MACD, signal, histogram, EMA(9),
RSI(14) and ATR(14) all stayed within budget on the final 2,084 rows.
The full comparison retains earlier differences. The export does not
establish the initial history, exact settings or output precision.

## Native v6 findings

The supplied synthetic, gap and event studies now match all 23 supported
outputs across 1,000 closed bars per study. The future study now exercises five more supported functions. These checks cover fixed inputs and settings.

- EMA starts with the first full sample mean. MACD(12,26,9) first emits
  the line on bar 26 and signal and histogram on bar 34 (one-based).
- Highest, lowest and stochastic require complete initial windows.
  Stochastic holds its previous value when the range becomes zero.
- EMA and RMA retain state but emit missing values on gaps. WMA carries
  the previous observation within the window and leaves gap rows blank.
  RSI uses adjacent changes. SMA and standard deviation count valid samples.
- In the event fixture, a departure from equality without a previous
  opposite side triggers crossover but not cross. The compiler matches all
  63 such events on which PineTS differs.

These changes are confined to v6 compiler calculations. Earlier versions
keep their existing interpretation. Previously generated modules embed
the old runtime and need regeneration to use the corrected code. Public
Bamboo TA EMA and MACD retain the first-price seed. The framework reports
the v6 discrepancies and tests the legacy seed separately.

### Truncated market exports

The two original market CSVs end after the first 31 outputs at BTA_abs.
The normal importer still rejects incomplete files. Use the diagnostic
option below only for this exact layout and cadence. It infers the start
from 1,001 consecutive study rows, drops the last row, skips VWMA and
never admits a partial file into the reference database. Without the
identity, closed-bar and precision plots the comparisons remain provisional.
The symbol in the database is operator-supplied from the export instructions.

```bash
python tools/native_tradingview.py --hashes "$review/before.json" \
  --framework "$ORIGINAL_REPORT" --recheck "$CURRENT_REPORT" \
  --market-prefix market5 "$CSV/market5.pine.csv" \
  --market-prefix market14 "$CSV/market14.pine.csv"
```

Use the original and new compiler verification report.json paths. Replay
checks the engine version and fixture and probe digests. Of the original 81 comparisons, 67 are now within the
PineTS budget at unknown precision, including three MACD outputs after
extending the 16-bar boundary fixture to 96 bars. Fourteen still differ.
Seven concern strict true range, where both market exports show a
missing first bar. Seven concern Keltner basis warm-up, resolved below using the supplementary exports. A separate cross
difference appears on the boundary fixture. The [reviewed verdict](../pine-compiler-verification-framework/README.md#reviewed-outcome)
keeps these measurements visible and reports OPEN for incomplete evidence. Native observations on related inputs do
not automatically certify the original fixtures.

Across 60 comparable market outputs, one five-bar population deviation
on the four-hour chart falls outside the external budget. Independent
decimal arithmetic confirms the stable compiler value. Retain the
difference without relaxing tolerance or altering the formula.

For additional evidence use [market14_extra.pine](pine/market14_extra.pine)
on the original daily chart and [market5_extra.pine](pine/market5_extra.pine)
on the original four-hour chart. These shorter scripts include the
Keltner outputs, overlapping checks and provenance plots. Ingest with
the case names market14_extra and market5_extra. Their results are
separate from the original full-study contract.

### Keltner warm-up resolved for the tested v6 settings

Both supplementary BINANCE:BTCUSDT exports confirm the compiler's
`ta.kc(close, n, 1.5)` initialization. Bar numbers below start at one.
Each comparison covers 1,000 closed candles, including missing positions.

| Chart | Length | First basis | First upper and lower | Paired values | Maximum absolute error |
|---|---:|---:|---:|---:|---:|
| Daily | 14 | 14 | 15 | 2,959 | 4.37e-11 |
| Four-hour | 5 | 5 | 6 | 2,986 | 1.46e-11 |

The price EMA starts with the mean of the first n closes. Strict true
range needs a previous close, so its first observation is on bar two.
The width EMA needs one additional bar. The middle line is available
before either band. The two exports and independent scalar calculations
agree with the compiler within absolute 1e-9, including the missing masks.

For each of the seven historical comparisons (synthetic, wave and BTC
at both lengths, plus the length-five boundary fixture), PineTS 0.13.2
omits exactly the first basis value. The same discrepancy occurs in both
native comparisons. This resolves the warm-up rule for the tested cases.
The raw PineTS discrepancies remain visible. Native exports use different
candles from the seven historical fixtures. The full market studies
remain incomplete and the supplementary studies are reported separately.

Run the focused regression with
`python -m pytest -q tests/test_native_tradingview.py -k keltner`.
