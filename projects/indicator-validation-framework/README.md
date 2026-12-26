# Bamboo TA — Indicator Validation Framework

Use this offline workflow for independent evidence before approving new or
changed baselines. It does not publish to GitHub or a package registry.
Generated reports, chart data and review metadata belong in the ignored
`local/` directory. Do not commit provider data or private strategy settings.

## Quick start

Run from the repository root with the development environment active.

```bash
project=projects/indicator-validation-framework
python tools/validation_pilot.py --exhaustive
python tools/validate_tradingview.py "$CSV" --interval 4h
```

Open `projects/indicator-validation-framework/local/index.html` in a browser.
Use the search box, select a report and choose an output. Toggle the two
lines, zoom and pan, hover a candle or jump to the next difference. Grey
marks excluded history. Download the mismatch rows or read the JSON
manifest to inspect settings, checksums, first valid bars and timing failures.
Row numbers are zero-based. The report is self-contained and sends no data.

### Verify with TradingView

1. Select ordinary candles on a single venue, instrument and interval.
   Load sufficient prehistory first. Disable duplicate volume indicators.
2. Open [the reference script](reference.pine) in the Pine Editor, add it
   to the chart, and confirm the Volume and TV_* columns are available.
   If a plot is missing, expose it as a numeric plot in a local copy. Update
   the recorded script hash after reviewing that copy.
3. Download chart data with timestamps in UTC or Unix format. Keep the
   original CSV unchanged. Record the symbol, exchange, interval, timezone,
   candle type, session, indicator version, settings, source permissions and
   export precision in a local case configuration.
4. Use [the ten-case configuration](reference.json) for the supplied reference
   script, or adapt [the example export mapping](sample.json) for an existing
   chart. The example uses inferred settings. Never assume a chart label
   identifies the formula. Each batch and case ID selects a report directory.
   Use fresh IDs to retain separate runs.
5. Check every difference, including signals with identical prices. Record
   visual approval separately. The tool leaves visual review pending.

```bash
python tools/validate_tradingview.py "$CSV" --interval 4h --drop-last --config "$project/reference.json" --every-from 100
```

Replace `$CSV` with the export path. For a chart using the example column
names use `--config "$project/sample.json"`. Omit `--drop-last` only if the
final candle was closed at export. To keep the script hash check in a local
configuration copy both reference files together. Do not combine data from
different venues to extend a warm-up. For an n-bar rolling window and k
full comparisons, load at least n + k − 1 closed candles. Match the starting
bar or reconstruct the seed for recursive and cumulative calculations.

See [TradingView export](https://www.tradingview.com/support/solutions/43000537255-how-to-export-chart-data/)
and [repainting](https://www.tradingview.com/pine-script-docs/concepts/repainting/).

## A–D. Acceptance and independent evidence

- The export reader requires time, open, high, low, close and volume. It
  rejects irregular intervals, duplicate times, invalid OHLCV and malformed
  records. Session gaps require a separate reviewed calendar. Empty and
  repeated plot titles receive positional labels such as unnamed_15 and Plot#2.
- A case maps Bamboo output names to CSV columns in `outputs`. Use `params`
  for non-default arguments, `signals` for additional exact-valued columns
  and `start` for a predeclared comparison boundary. The report records both
  full and scored first-valid rows. Investigate every excluded warm-up.
- Decimal tolerance is fixed at 1e-9 absolute with no relative tolerance.
  Indices, missing positions, binary events and directions must agree exactly.
  An empty comparison or constant signal supplies insufficient evidence.
  Include positive and negative events. Verify price and volume precision too.
- CSV precision is unknown by default. Only declare a numeric `decimals`
  per case when export resolution has been independently established. A
  display setting or a few trailing digits do not establish precision.
  Less than nine decimal places leaves numeric validation open. The field
  records a reviewer assertion. Raw counts remain visible even for
  insufficient precision. MATCH only describes the mapped interval and
  stored values. It cannot certify unmapped columns or a whole indicator.
- Exit 0 means the selected comparisons and timing probes passed or that
  inspection alone was requested. Exit 1 indicates an exception or an open
  comparison. Inspect each manifest. Never use a partial mapping as complete
  evidence. The CLI targets registered numeric OHLCV candle outputs.
  Additional data sources, reductions and future projections need separate
  adapters. Ichimoku comparisons use the historical frame only.

### Reference inventory

| Evidence | Coverage | Limit |
|---|---|---|
| Supplied chart | 300 four-hour rows, 38 fields, 299 retained | Inferred settings and unknown seed |
| Analytical wave | 10 existing functions, 21 output series, 160 rows | Fixed conventions and selected outputs |
| PineTS | 530 archived array pairs, seven current wave replays | Alternative runtime |
| PyneCore | 61 archived pairs | Historical comparisons only |
| EMA5x11 | 10 archived pairs | Historical experiments |
| TradingView verification script | Ten cases with dedicated numeric plot labels | Requires a new external chart export |

To inspect the historical archive, set `$ARCHIVE` to the directory holding
its checksums, CSV and stored arrays. The pilot verifies the consumed files.

```bash
python tools/validation_pilot.py --archive "$ARCHIVE" --exhaustive
```

The previous study used 1e-8. Re-scoring 601 stored numeric pairs at 1e-9
gave 430 matches, 168 differences and three pairs without overlap. These
are array comparisons, not distinct indicators. See local/archive.json.
Current PineTS wave replays matched SMA and Bollinger outputs. EMA, RSI,
ATR, MACD and Supertrend differed. Inspect seed, smoothing and direction
conventions before changing any code. Historical mismatches are diagnostic
and do not alter or approve the release baseline.

## E–H. Timing, datasets, reports and individual evidence

For each cut the validator reruns the closed-bar calculation on the prefix
and then on a full sample with later prices and volumes perturbed. It compares
all outputs available up to the cut. The default checks selected boundaries.
Use `--every-from N` to test every prefix starting with N observations. Choose
N large enough for each function to return its output. This detects many
future leaks. It cannot replay intrabar updates, feed revisions or external
timeframes. For each of those, collect live snapshots and compare them again
after bar close and reload. Record both observation time and signal time.

The synthetic suite covers rising, falling, flat, oscillating, stepped,
tied, large, zero-volume, short, missing, gapped and duplicate samples.
The complete ten-function oracle uses the wave. Edge cases exercise selected
contracts and importer rejection paths. Injected failures include an incorrect
number, a shifted event, a backdated pivot and future data leakage.

Each case directory contains manifest.json, report.html and differences.csv.
The dashboard includes every registered function, with explicit missing
evidence. Record reviewer, date, run identity, selected settings, rationale
for any exclusion and remaining discrepancies separately. For local approval
use the [review template](review-template.json). Never infer visual approval
from numeric results or edit a generated manifest to manufacture a pass.

## I–K. Baselines, pilot and release

Run the [baseline workflow](../../documentation/indicator_baselines.md) before
and after each change. Retain the same interpreter and temporary snapshot.
The case manifest records the baseline manifest digest and the source module,
validator and input hashes. Only a reviewed independent result justifies a
new candidate. Inspect the exact change set before promoting it.

```bash
review=$(mktemp -d)
python tools/indicator_baselines.py compare --write-hashes "$review/before.json"
python tools/validation_pilot.py --exhaustive
python tools/indicator_baselines.py compare --check-hashes "$review/before.json"
python -m pytest -q tests/test_validation_framework.py
```

The analytical pilot checks SMA, EMA, normalized RSI, rolling ATR, population
Bollinger bands, MACD, Supertrend, historical Ichimoku, Double MACD X lines
and confirmed fractal prices, and a 40-sample normalized Gaussian smoother.
The release script runs the bounded offline pilot after the baseline gate.
Chart exports and archived pairs remain local diagnostics. A successful
release check does not imply TradingView parity. See the [development
guide](../../documentation/indicator_development.md) for the remaining
contracts.

### Supplied export findings

The last possibly incomplete candle was excluded. The 20-bar basis and
100-bar mean matched all 280 and 200 complete windows respectively. With
a 20-bar population deviation and multiplier two, each outer band exceeded
1e-9 on 203 of 280 rows, with a maximum near 6.23e-9. A separate direct
population-deviation calculation also showed small deviations. The source
and numeric method need confirmation. OBV and the default SMI MFI case
differed. The OBV changes do not equal signed exported volume. A different
initial cumulative value alone cannot explain this. Confirm the original
scripts, volume type, smoothing and parameters before diagnosing a defect.
No unlabelled plot was guessed and no parameter was tuned for a pass.


### Daily chart and signal timing

The [daily example](daily.json) uses the date-only export format. Daily
labels use UTC midnight as a stable key. The labels do not establish an
exchange or exact intraday session times. A file name is a hint, not proof
of venue. Keep the two markets separate.

```bash
python tools/validate_tradingview.py "$CSV" --interval 1D --drop-last --config "$project/daily.json"
```

This mapping compares all available history and repeats selected tests after
500 observations for diagnosis. This cutoff is specific to the study. It
does not override full-history results or establish a universal warm-up.
The optional inputs field can route an external plot to a series argument.
For example, the RSI average test checks smoothing of exported RSI in
isolation. It does not validate the underlying RSI.

For sparse numeric markers only, list outputs in presence to interpret a
nonblank cell as an event. Do not use presence for continuous zero/one plots.
A confirmation_bars entry adds a separate delayed comparison in the JSON
manifest. It cannot change the original verdict. Inspect the chart script's
plot offsets before deciding whether a shift was intentional. For ordinary
binary signals use signals and export explicit zero and one values.

The daily study retained 2,584 observations. On the final 2,084 rows the
EMA, RSI, three MACD outputs, two Double MACD X lines and four historical
Ichimoku outputs agreed within tolerance under the inferred settings.
The initial rows, ATR, Supertrend, outer Bollinger bands and bullish
divergences require separate review. ATR followed the 14-period Wilder
recurrence while the existing average_true_range uses the arithmetic mean.
The 56 long and 50 short trend entries agreed on the original timeline.
All 34 regular bearish divergences aligned at the two-bar confirmation
delay. Only 11 bullish events aligned after that delay. Four were reference
only and seven Bamboo only. Constant or blank signals remain untested.
