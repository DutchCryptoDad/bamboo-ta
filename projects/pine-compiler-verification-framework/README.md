# Bamboo TA — Pine Compiler Verification Framework

Local verification of the [v3 compiler](../local-pine-script-compiler/README.md).
The framework is a development tool. It never registers a new indicator,
changes reference outputs or submits code to an external service.

## Run locally

Use an already prepared development environment. Set ARCHIVE to the local
pinescripts.db path. The archive is opened read-only. No install or
credential is required by the verifier. The optional local PineTS engine
uses supplied bars only. No external market data provider is configured.

```bash
review=$(mktemp -d)
python tools/indicator_baselines.py compare --write-hashes "$review/before.json"
python tools/verify_pine_compiler.py --archive "$ARCHIVE" --hashes "$review/before.json"
python tools/indicator_baselines.py compare --check-hashes "$review/before.json"
python -m pytest -q tests/test_pine_compiler_verification.py
```

Omit --archive for the repository probes alone. Omit --hashes to generate
a same-run snapshot automatically. Both baseline checks still run.
Each invocation prints a new private local/run-* directory. Inspect
index.html and report.json in that directory. A missing final report means
the run did not finish. Only repository-authored probes and reviewed archive
revisions with matching SHA-256 digests are eligible for execution.
Do not pass arbitrary sources into the internal fixture helpers.

Exit 0 requires all evidence to pass. Exit 1 indicates open evidence
without failures. Exit 2 indicates unexplained differences, a missed injected fault
or a contract failure in a completed report. A successful pytest run
verifies the framework itself. It cannot certify the compiler.
See [current decision rules](#reviewed-outcome) for reviewed differences and open evidence.

## Evidence model

- Compile the same authored Pine probes into local Python modules and run
  the emitted functions. Compare their values, indexes, ordered columns
  and missing rows with the plain and optimized instruction graphs.
- Compare 48 calculation outputs at lengths 5 and 14 across 1,200
  synthetic, 320 wave and 1,500 historical BTC daily bars. MACD uses
  12/26/9 and pivots use two left and two right bars. Additional probes
  cover five distribution and event-history calculations, five state and signal outputs, flat bars, zero volume, pivot ties,
  transitions from equality and missing intermediate values. The last
  case has finite input bars with explicit NA values inside the study.
- Compare with independent scalar calculations and eleven Bamboo TA
  indicators. These are SMA, EMA, WMA, HMA, RSI, ATR, ROC, momentum, VWMA,
  Bollinger Bands and MACD. Use the existing chart variants for RSI and
  ATR and stable population deviation for the bands.
- Recheck eight archived studies from the v3 pilot. Replay the original
  Pine sources for IDs 119, 7063, 18305 and 56992 in local PineTS.
  The other four use the reviewed scalar mappings only, with Bamboo TA
  evidence where supported. No remote or native TradingView replay
  is implied. A local engine disagreement alone cannot identify which
  implementation is wrong.
- Run truncation and changed-future checks on generated modules. Only
  closed historical bars are covered. No intrabar or feed revision
  guarantee is possible from these fixtures.
- Test the default and --signals routes separately. Compare the full
  expected schema before inspecting individual values. Preserve exact
  signal flags and missing positions. The [precision policy](../indicator-validation-framework/README.md#precision-for-new-and-existing-indicators)
  applies to initial numeric comparisons. Known contracts and regressions
  retain absolute 1e-9, zero relative tolerance and exact baseline hashes.
- Inject 17 controlled faults in temporary fixtures and outputs, including
  wrong windows, source, smoothing, pivot confirmation, missing signals,
  index shifts, timing leaks, small event changes and regression drift.
  Controls must be informative. Mutation results apply only to these faults.

## Reviewed outcome

The verifier retains
each raw comparison and records a separate decision and a count by cause.
The [native workflow](../native-tradingview-compiler-verification/README.md)
checks chart exports independently. Keep raw exports and generated reports
local. The [indicator development guide](../../documentation/indicator_development.md)
covers the review process.

| Reviewed comparison | Decision requirements |
|---|---|
| PineTS 0.13.2 strict true range | Exactly one missing mismatch on the first candle. The high-low fallback reproduces the engine series. |
| PineTS 0.13.2 Keltner basis | Exactly one missing mismatch at zero-based index 4 or 13. Joint channel warm-up reproduces the engine series. |
| PineTS 0.13.2 cross | One early trigger on departure from equality at index 3. Reproduce the complete event series. |
| Pinned Squeeze study | The first-range alternative reproduces every state. Only the neutral and corresponding direction flags differ at index 19. Require passing timing and mathematical checks and no regression failure. |
| Public EMA and MACD | The first-price seed must match the legacy route and the independent v6 calculation must match the compiler. Preserve both measurements. |

## Closure checks

The compiler verifier and
[native audit](../native-tradingview-compiler-verification/README.md) both
remain **OPEN**. The independent formula coverage check passed. It cannot
override either verdict. No public indicator or calculation baseline changed.

## Local evidence

The 15 probes returned 452 direct scalar matches. All 320 candles in the
original wave have equal opens and closes. Ten constant signal controls and
one empty held series remain visible. The active fixture preserves the
timestamps, closes, high, low and volume. Its opens alternate by 0.25
above and below the close in pairs. Each length produces 159 crossings
with 80 upward and 79 downward events. Held values begin on the third bar.
Coverage links each flat control to the same source on different input.
Missing, moved or incorrect outputs remain blocking.

All 17 injected faults were detected. All eight pinned archive studies
passed their mapped mathematical comparisons on three datasets (99 output
comparisons). The [original scope](#run-locally)
and per-study unmapped outputs remain in the reports. PineTS 0.13.2 rejects
the v4 source for 7063. The 119 replay now requires all five numeric plots
and three additional fill labels before comparison. The earlier Squeeze
first-range discrepancy is still reproduced.

The runner hashes a validity byte and big-endian IEEE 754 double per cell
in row and plot order before serialization. Python checks the same bytes
after decoding. Missing values and zeros remain distinct, signed zeros
are normalized. The eleven PineTS probe runs passed this check. This
verifies the transport only. The installed engine's precision helper
defaults to ten decimal places, but its use varies by operation. Retain
unknown precision until independently established per output.

## Market diagnostics

| Evidence | Four hours, length 5 | Daily, length 14 |
|---|---:|---:|
| Identical timestamped OHLC bars across exports | 999 | 1,000 |
| Complete overlapping VWMA windows | 995 | 987 |
| VWMA differences outside the external budget | 0 | 0 |
| Equal standard deviations using the second moment | 996 / 996 | 986 / 987 |
| Maximum absolute second-moment discrepancy | 0 | 6.55e-11 |

The alternative sqrt(mean(x²) − mean(x)²) reproduces the previously
reported four-hour discrepancy exactly. This is evidence for a floating
point explanation. It cannot establish the platform's implementation.
Keep the stable centered calculation and the 42-digit decimal control.
The alternative is diagnostic only and never feeds the compiler.

All six complete exports matched. The first 31 outputs in each truncated
market file lack the study marker, precision calibration, index, explicit
volume and confirmation fields. The four-hour histories differ by one
bar. Require complete, independently identifiable market5 and market14
evidence before native approval. Do not splice the existing files or infer
the missing metadata. The precision diagnostic requires no new study.

## Final verification report including the five new operations

The earlier run before the active wave had 12 cases. All five new scalar comparisons
match, bringing the totals to 351 matches, ten cases without transitions
and one without numerical overlap. The original 81 engine comparisons
now have 67 within the external budget at unknown precision and 14 known
first-bar differences. The boundary cross, archive Squeeze and public
seed comparisons are tracked separately.

The saved [future study](../native-tradingview-compiler-verification/pine/future.pine)
was replayed on 1,000 confirmed daily candles. Each output has identical
missing positions. The table counts only paired finite observations.

| Operation | Settings | Compared | Outside external budget | Maximum absolute error |
|---|---|---:|---:|---:|
| ta.variance | 5, population | 996 | 0 | 9.537e-6 |
| ta.percentile_nearest_rank | 5, 90% | 996 | 0 | 0 |
| ta.percentile_linear_interpolation | 5, 90% | 996 | 0 | 0 |
| ta.valuewhen | close crosses above open, occurrence 0 | 998 | 0 | 0 |
| ta.barssince | close crosses above open | 998 | 0 | 0 |

All 4,984 comparisons satisfy the native profile. The external floating
budget is 1e-8 + 1e-10 times the absolute reference value. The maximum
variance difference is reported in squared price units. It is not a
claim of absolute 1e-9 agreement on chart data. PineTS differs from the
native variance on one row. The compiler matches the chart there.
The scalar probe checks the 25th percentile on five samples, a prior
occurrence and exact event counts. See the [calculation contracts](../../documentation/indicator_development.md#distribution-and-event-history-in-the-local-compiler).

The native verdict remains OPEN because the two original market exports
are partial. Their diagnostics and the supplementary exports do not
replace complete reference sets. The incomplete five-bar deviation
case remains visible. Archive consistency, public-library regression
and native parity are separate checks.

## Repeat locally

Use a fresh hash snapshot and reviewed local inputs as described in the
[finalization procedure](#run-locally).
Set FRAMEWORK to the new report.json, CSV to the local export folder and
PREVIOUS to the preceding trial.jsonl. Keep all raw evidence local.

```bash
python tools/native_tradingview.py --hashes "$review/before.json" \
  --recheck "$FRAMEWORK" --market-prefix market5 "$CSV/market5.pine.csv" \
  --market-prefix market14 "$CSV/market14.pine.csv"
python tools/native_pine_trial.py --archive "$ARCHIVE" --previous "$PREVIOUS" \
  --hashes "$review/before.json"
```

See the [v4 handoff](../local-pine-script-compiler/V4.md) for the frozen archive counts and remaining work.
