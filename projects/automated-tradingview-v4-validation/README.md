# Bamboo TA — Automated TradingView V4 Validation

This offline workflow prepares four Pine v6 studies for the [25 Expansion 002
ports](../pine-script-indicator-expansion-002/README.md). Each study exports
two configurations per function. Check the review notes below for native coverage. A PineTS run or a locally generated CSV cannot establish V4.

## Quick start

Use the repository development environment. Set ARCHIVE to the original
SQLite database. The commands below run from the repository root.
Keep the same checkout and Python environment throughout the review.

```bash
export ARCHIVE="/path/to/pinescripts.db"
python tools/validate_v4.py --project expansion-002 --generate
python tools/validate_v4.py --project expansion-002 --preflight
```

Generation checks each source revision, MPL header and SHA-256 against the
[registry](../pine-script-indicator-expansion-002/sources.json). It writes
Pine files and JSON mappings to this project's ignored `local/studies/`.
The [study fingerprints](study_hashes.json) cover the generated files.
Keep author notices and the license in place. The code only reads the archive.
It never connects to TradingView or uploads scripts, credentials or market data.
The optional preflight needs the [local PineTS setup](../automated-pine-script-validation/README.md).
It executes the generated files on synthetic and historical data. Expect
exit 2 for the recorded differences below. Investigate them with native exports.

| File | Indicators | Output series including alternate settings | Extra controls |
| --- | ---: | ---: | ---: |
| trend.pine | 9 | 46 | 3 |
| momentum.pine | 8 | 30 | 3 |
| volume.pine | 4 | 18 | 3 |
| volatility.pine | 4 | 14 | 3 |

### Export in TradingView

1. Use a standard time-based candle chart with continuous OHLCV history.
   Record the exact exchange, symbol, timeframe, session and chart type.
   A liquid cryptocurrency on a 4-hour or daily interval is a useful first
   test. Load the complete study history, preferably several thousand bars.
2. Open one generated file in the Pine Editor, save privately and add it
   to the chart without editing it. Keep the study precision at 12.
   Record any compiler error with the filename and line number.
3. Export chart data including study values and time in UTC or Unix format.
   Keep the first bar, blanks and all columns. Avoid spreadsheet conversion.
   Remove the study and repeat for each of the other files. Multiple studies
   in a single export also work if every plot title is preserved.
4. Save the original CSVs in this project's `local/exports/`. Names are
   arbitrary. Use a separate `--work` directory for another review campaign
   and run generation in that directory first. Preserve prior reports and
   any unresolved differences. Do not mix revised scripts or duplicate files.

The importer recognizes the generated plot prefixes, uses the study's
volume series and requires contiguous timestamps and bar indices starting
at zero. It checks a precision control, rejects fewer than four decimals
and always removes the final bar. The reviewer must still check actual
price, volume and plot precision, including any rounding by the export.
No external candles are appended. If the chart starts after the study's
seed, obtain a full export. Never shift events or discard warm-up rows.

### Compare and review

```bash
# Refresh independent evidence when absent or stale.
python tools/validate_expansion_002.py --archive "$ARCHIVE"
python tools/validate_v4.py --project expansion-002 --verify
```

The V3 command can return 1 for the BTC gap case. Inspect its combined
levels.json. Verification discovers the most recently completed Expansion
002 review or accepts `--evidence /path/to/review-directory`. Pass
`--interval 4h` to enforce one cadence. No matching evidence keeps V4 open.
Use the printed `run-*` directory. Open index.html for cumulative decisions.
Each linked report.html evaluates one dataset and shows the numerical
comparison, timing tests and first disagreement. differences.csv gives
the affected candles. summary.json lists missing cases and review filenames.

Inspect every `local/reviews/` file against the original chart and script.
Check version, exact settings, seed, first knowable candle, signal timing
and precision. Record reviewer and UTC date. Document the cause of each
listed PineTS finding in preflight_resolution before clearing resolved
entries from unresolved. Leave unresolved issues in place. Visual review
has its own field. Never approve a fixture, unknown source or incomplete
export. Rerun verification after review. Changing an input, report or
configuration invalidates the association with an earlier review.

Exit 0 requires a reviewed V4 pass for every configuration. A reviewed
dataset with only missing transitions stays OPEN individually. It can be
covered by a separate V4 pass for the same configuration and scope.
Exit 1 indicates missing evidence, pending review or uncovered inactivity.
Exit 2 indicates invalid input or a comparison failure.
Signals, transitions, timestamps and missing positions must match exactly.
The initial new-indicator external comparison records any use of the
four-decimal truncation exception. Regression checks retain absolute 1e-9,
zero relative tolerance and exact hashes. V5 requires a separate strategy
replay. See [validation levels](../../documentation/validation_levels.md).

## Scope and implementation review

| Phase | Deliverable |
| --- | --- |
| A–B | Inventory of 25 original revisions with authors, licenses, source URLs and cryptographic fingerprints. |
| C–D | [Reviewed source extraction](../../tools/v4_studies.py), isolated function state, fixed inputs, named plots and no drawings. |
| E–G | Two settings per indicator, 108 output mappings, automatic CSV recognition and three controls per study. |
| H–I | Full-history, seed, precision and closed-bar checks through the existing comparison framework. |
| J–K | Per-candle CSV diagnostics, HTML reports, machine-readable summaries and a separate PineTS preflight. |
| L | [Local driver](../../tools/validate_v4.py) combines matching independent evidence and hash-bound native reviews. |
| M–N | Existing baselines and hashes preserved. [Tests](../../tests/test_validate_v4.py) exercise missing data, tampering, exact signals, evidence and review gates. |
| O | Reproduction and export instructions above. See the daily numerical review below. |

These are instrumented studies. Older Pine functions use v6 namespaces.
The original marker conditions become numeric signals on their confirmation
bars. Hidden Activity uses the plotted condition excluding anomalies.
Dahl evaluates its repeated SMA spread once and returns na for zero width
before smoothing. Defaults preserve the source settings. Alternate Turtle
Soup, rolling pivot, Composite Index, Dahl, Extreme Duration and Wick Pressure
cases also vary constants that were fixed in the source. These are explicit
research variants. Review the [extraction map](../../tools/v4_studies.py)
when interpreting a native discrepancy. This implementation is specific to
Expansion 002. New projects require their own reviewed extraction map.

## Recorded preflight

The initial PineTS 0.13.2 run produced 79 passes, 20 failures and one case
without transitions across 100 configuration/dataset pairs. See the
[open findings](preflight_findings.json). Treat these as diagnostic evidence.
Check the native output before attributing a difference to either engine.

| Finding | What to inspect |
| --- | --- |
| Larry Williams Proxy Index, Dahl Oscillator, Katsanos Congestion Index and Time Series Lag Reduction Filter | Initial EMA values, prior history, missing positions and propagation into later values. |
| Turtle Soup Extremes | Synthetic candle 22, low event and the four preceding windows. |
| Wick Pressure Score and Historical Volatility Differential | Small BTC differences crossing the four-decimal boundary. Check variance, weighted windows and reference precision. |
| Gap Size | The default BTC case has no 1% transitions. Use another real series with actual gaps for a complete native case. |

A separate local CSV rehearsal exercised the importer with independently
calculated data and no manual approvals. It is intentionally excluded from
the native review. Generated studies, CSVs, reviews and reports stay local.

## EMA review

The initial analytical and manual PyneCore studies both started the EMA
at the first observation. This shared assumption made the old V3 check
insensitive to a seed error. On the BTCUSDT daily export starting at bar
297 the default lag EMA was off by 9.149646713851325 at the first exported
bar. The SMA seed reproduces both EMA series for all 3,123 closed bars
when initialized from the full OHLCV history of the volatility study.
The overlapping OHLCV values and timestamps match exactly.

The four ports using this helper now start with the mean of the first
complete set of valid observations. Subsequent values use the previous
average plus 2/(length+1) times the deviation from that average. Missing
observations skip state updates. The independent engine now calls its
built-in ta.ema directly. Original study files, settings and plot hashes
remain unchanged. The earliest default EMA is candle 100 for lag reduction
(filtered series on 101), 17 for Katsanos, 8 for Larry Williams and 84 for
Dahl when the normalized spread is defined as soon as possible.

The repeated PineTS preflight had 95 passes, four differences and one
inactive case. The remaining diagnostics concern Turtle Soup, Wick Pressure
Score, Historical Volatility Differential and Gap Size. Keep the synthetic
and native reviews distinct. A partial export can test the visible segment
using independently verified earlier inputs, but cannot establish V4.

### BINANCE BTCUSDT daily numerical review

All four exports start at bar 0 and share 3,420 identical closed OHLCV
candles from 2017-08-17 through 2026-12-27 UTC. The final open bar was
excluded from each file. The complete exports replace the earlier
partial comparison from bar 297. The 1,231 discrepancies in the initial
lag filter comparison are resolved, including verification of its seed.

| Study | V4 configurations | Finite comparisons | Maximum absolute error (upper bound) |
| --- | ---: | ---: | ---: |
| Trend | 18/18 | 156,661 | 5.83e-11 |
| Momentum | 16/16 | 102,037 | 6.26e-10 |
| Volume | 8/8 | 61,497 | 3.56e-15 |
| Volatility | 7/8 | 47,514 | 5.34e-14 |

All 367,709 finite comparisons across 108 series agreed within 1e-9
without the four-decimal exception. Missing positions and discrete
outputs matched exactly. The default Wick Pressure Score and its signal
first appear on candles 24 and 79 respectively, counting from one.
The earlier PineTS precision differences did not recur on the native data.

BTCUSDT alone covers 49 of 50 configurations. The default 1% Gap Size
condition never changed state. The largest observed absolute gap was
0.807938%. The alternate price threshold produced 350 upward and 356
downward events.

### Supplemental DOGEBTC daily review

Keep the four primary CSVs in `local/exports/`. Place the complete
BINANCE:DOGEBTC daily volatility CSV in `local/supplemental/gap_size/`
and rerun the verification and review steps above. This directory selects
only default Gap Size before comparison. The importer still requires the
complete volatility study and its control columns. Record the inactive
BTCUSDT result and the supporting DOGEBTC export in the review. Retain
any unresolved issues. A duplicate CSV cannot supply independent evidence.

The supplemental export starts at bar 0. Excluding the last open candle
leaves 4,762 closed bars, including 2,028 zero-volume bars supplied by
TradingView. These bars do not establish active trading history.
All 19,047 finite comparisons agreed exactly. The first gap is undefined
and its three flags are false. All 154 upward and 131 downward events
matched on the same candles.

Four upward events were missed because a 1% gap evaluated to
`0.9999999999999898`. Gap Size now compares both operands rounded to nine
decimals and retains the full plotted value. A separate decimal check of
the source prices confirmed the trigger decisions. All 814 regression
hashes remained unchanged for this correction.

**Combined V4 PASS** covers 50 configurations across 51 reports and
386,756 finite comparisons. The inactive BTCUSDT default row remains
OPEN on its own. Visual review and V5 strategy replay are separate.

### Rechecking a release candidate

Regenerate the Expansion 002 evidence after changing the package version,
implementation, validator or engine driver. Keep the checkout fixed until
the native comparison finishes. Use the same environment for both runs.
A previous review cannot approve a new manifest hash.

The December 2026 review covered 386,756 finite comparisons across both
markets. No output required the four-decimal exception. For an independent
check of the 1% threshold, compare 100 times the absolute difference
between the open and previous close against the current open using the CSV
decimal prices. The denominator is the current open. The combined result
covers the 50 reviewed settings only. Keep the numerical review records
local and visual inspection separate.

### Earlier EMA baseline review

The reviewed baseline change is limited to the four EMA ports across
direct, accessor and pipeline calls. The other 802 output hashes match
the pre-correction snapshot. Rebuild stale validation reports after any
implementation change. Raw files and review records remain local.
