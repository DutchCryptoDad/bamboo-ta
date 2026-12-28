# Bamboo TA — Indicator Validation Framework

Use this offline workflow for independent evidence before approving new or
changed baselines. It does not publish to GitHub or a package registry.
Generated reports, chart data and review metadata belong in the ignored
`local/` directory. Do not commit provider data or private strategy settings.

See [validation levels V0 through V5](../../documentation/validation_levels.md)
for cumulative approval and strategy checks.

The [V3 pilot](../../documentation/validation_levels.md#reproduce-the-v3-analytical-pilot)
pairs the full ten-case analytical run with the local PyneCore reference.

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

## Validation profiles

Choose by evidence source before the first comparison. These profiles apply
to the development tools only. They do not change indicator calculations.

| Profile | Absolute | Relative | Applied to |
|---|---:|---:|---|
| `regression` | 1e-9 | 0 | Existing baselines, prefix reruns and future changes |
| `mathematical` | 1e-9 | 0 | Independently calculated reference values |
| `external` | 1e-8 | 1e-10 | TradingView CSV, third-party library output and archive comparisons |

For finite numeric pairs the inclusive limit is
`abs(actual - expected) <= atol + rtol * abs(expected)`.
At a reference value of 100,000 the external limit is 0.00001001.
Exact outputs use zero for both tolerances. Explicitly map crossovers,
trade flags and trend direction in `signals` when stored as floats.
A continuous signal line such as MACD still uses numeric tolerance.
Test derived decisions separately, especially near thresholds.
Missing positions, timestamps and the independent precision gate remain strict.

```bash
python tools/indicator_baselines.py compare --profile regression
python tools/validation_pilot.py
python tools/validate_tradingview.py "$CSV" --config "$project/sample.json" --interval 4h --drop-last --profile external --output "$project/local/external"
python tools/validate_tradingview.py "$CSV" --config "$project/sample.json" --interval 4h --drop-last --profile regression --output "$project/local/regression"
```

The baseline command only accepts `regression`. The analytical pilot always
uses `mathematical`. The CSV command uses `--profile`, then the top-level
JSON field `"profile"`, then `external`. Python callers of `compare` and
`dossier` retain the strict regression default. Keep separate output roots
to preserve reports. The manifest records the profile, effective tolerances
and strict timing checks. The chart draws the per-row limit in red.

The original daily and four-hour Bollinger upper bands exceeded the strict
limit on 1,501 of 2,565 and 203 of 280 rows respectively. Both outer bands
had zero exceedances on both exports with `external`. The status remains
`PRECISION_UNKNOWN` until the export precision is confirmed. Historical
counts below describe the earlier strict comparisons.

## A–D. Acceptance and independent evidence

- The export reader requires time, open, high, low, close and volume. It
  rejects irregular intervals, duplicate times, invalid OHLCV and malformed
  records. Session gaps require a separate reviewed calendar. Empty and
  repeated plot titles receive positional labels such as unnamed_15 and Plot#2.
- A case maps Bamboo output names to CSV columns in `outputs`. Use `params`
  for non-default arguments, `signals` for additional exact-valued columns
  and `start` for a predeclared comparison boundary. The report records both
  full and scored first-valid rows. Investigate every excluded warm-up.
- Apply the selected profile to continuous numeric values.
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
| Analytical wave | 10 existing functions, 43 output series, 160 rows | Complete analytical mappings for the pilot settings |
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
The analytical pilot uses a wave and a second signal-rich wave for Double MACD X. Edge cases exercise selected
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
Bollinger bands, MACD, Supertrend, historical Ichimoku, Double MACD X and
Nadaraya Watson Smoothers. Every case under `analytical/` must attain V2.
The external archive and chart retain their own narrower mappings.

| Indicator | Analytical settings | Evidence |
|---|---|---|
| Supertrend | Length 10, multiplier 3 | Six outputs including both trailing bands and masked long and short lines. Direction starts after ten bars. |
| Double MACD X | Counter-trend entries and both hidden divergences enabled | All 18 outputs including Atlas, choppiness, marker spacing, four divergence flags and both entry types. Compare successive same-side extrema at source prices and emit on confirmation two bars later. |
| Nadaraya Watson Smoothers | Lookback 40, bandwidth 8 | Five outputs including both masked estimates, slope direction and signed reversals. Normalize only the available trailing weights. |

Separate `defaults/` reports cover Supertrend length 7 and the 500-sample
smoother on 540 bars. Both must attain V2. The default Double MACD X
configuration disables four flags. Require exact zeros on all bars and
retain NO_TRANSITION and V1 for that configuration. Only the enabled
configuration establishes V2. The pilot checks both configurations on
identical candles with asymmetric wicks and multiple oscillation periods.
The original indicator defaults and the strict comparison rules are unchanged.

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

## Chart compatibility review

The results above describe the original defaults. All five new switches are
keyword-only. Existing calls, output names and the reviewed numeric corpus
are unchanged. Use distinct prefixes when running variants together. Record
these options in cache keys and keep categorical modes fixed in optimizers.

| Function | Explicit option | Calculation |
|---|---|---|
| average_true_range | tradingview=True | First full mean of true range followed by Wilder updates |
| relative_strength_index | tradingview=True | Seed positive and negative differences separately, then use Wilder updates |
| supertrend | tradingview=True, length=10, multiplier=3.0 | Seeded ATR and two independently trailing bands. Direction remains positive for up |
| bollinger_bands | stable=True | Recompute population deviation on each complete window with default ddof=0 |
| stochastic_momentum_index_mfi | variant="pine" | DCD v6 formula with default close, 13/13/5/5, EMA and nearest ranks |
| stochastic_momentum_index_mfi | variant="double" | Inferred four-hour chart formula, separately double-smoothed distance and range |

The [fixed mapping](reference.json) selects the chart options for its four
affected indicators. The [Supertrend rules](https://www.tradingview.com/support/solutions/43000634738-supertrend/)
start down at the first full ATR. On complete data the first available ATR
and Supertrend use row length minus one, RSI uses row period for drift one.
Use the same venue, instrument and timeframe for any additional history.
A missing recursive state cannot be recovered from a different market.

### Reproduce the review

Set DAILY and SAMPLE to the original daily and four-hour CSV paths. The
first two commands retain the raw comparisons alongside diagnostic cases.
They return 1 while mismatches or insufficient evidence remain. The third
command prints independent diagnostics and never grants approval.

```bash
project=projects/indicator-validation-framework
python tools/validate_tradingview.py "$DAILY" --interval 1D --drop-last --config "$project/daily.json"
python tools/validate_tradingview.py "$SAMPLE" --interval 4h --drop-last --config "$project/sample.json"
python tools/audit_chart_references.py "$DAILY" "$SAMPLE"
```

- Daily ATR, RSI and both Supertrend lines have zero differences above
  1e-9 on the final 2,084 rows. The maximum absolute errors are 3.64e-12,
  3.56e-14 and 1.46e-11 respectively. Earlier recursive values still differ.
  EMA and MACD also converge. Ichimoku has missing early windows with zero
  discrepancies on overlapping values. All 33 chart cases pass the sampled
  timing checks. CSV precision remains unconfirmed.
- On both markets the stable outer bands agree with a 42-digit decimal
  calculation from the exported closes to within 2.92e-11. The exported
  bands exceed 1e-9 on 56 upper and 58 lower daily rows and six rows per
  band on the four-hour sample. Internal chart precision is unknown.
- The four-hour OBV column behaves as OBV minus its 20-period EMA. Assuming
  the first observed oscillator level, all 298 subsequent values agree
  within 1e-9. A cold start at zero still differs. The audit uses the
  initial level only for this conditional diagnostic.
- The supplied DCD v6 script smooths 100 times the centered MFI divided
  by its range. Its default EMA cannot produce the observed magnitudes
  above 90. Its plot titles also differ. Use [dcd.json](dcd.json) on a
  separate export of that script with default settings and full precision.
  The supplied chart instead agrees with 200 times the ratio of twice
  EMA-smoothed distance and twice EMA-smoothed range. The oscillator,
  signal, histogram and all three nearest-rank zones agree within 1e-9
  on the last 149 rows after excluding 150 for diagnosis. The original
  four-hour script and its initial state remain unverified.
- The supplied DOBLE MACD X v4 plots regular divergences two bars back.
  The audit uses the exported 5/15 line and strict five-bar extrema.
  All 241 fully observable chart peaks agree. Of 199 marked troughs,
  14 fail the rule and 54 valid troughs are missing. Eleven regular
  bullish events differ from the chart. After 500 rows both regular
  event streams from the supplied rules agree exactly with Bamboo.
  Signals stay on the confirmation bar. To resolve the chart discrepancy,
  export the same script revision with unshifted binary flags and both
  price inputs. Zero-valued Pine v4 numeric conditions are false, while
  the legacy Bamboo extrema can include zero. These data do not establish
  equivalence for that edge case.

### Precision for new and existing indicators

For a **new indicator** use the four-decimal rule in every initial numeric
reference comparison. Set `"new_indicator": true` on each new CSV case or
pass `new_indicator=True` to the comparison helper with the mathematical
or external profile. The compiler applies this to new pilot mappings.
An otherwise out-of-budget continuous value is acceptable when the signed
values truncated toward zero to four decimal places agree. For example,
3.12345678 and 3.12349876 both give 3.1234. Keep full precision in the
calculation and record the original difference and acceptance reason.
Require at least four documented decimal places. Unknown precision stays open.
Compare timestamps, missing positions, discrete signals and transitions
exactly. Test decision boundaries separately. Never shift events for a match.

For **changes to existing indicators** omit the new-indicator flag. Require
unchanged output hashes for behavior-preserving edits and retain the
regression checks at absolute 1e-9 and relative zero. A new approved baseline
also receives this protection. The four-decimal rule cannot authorize an
existing-output change, baseline replacement or timing exception.
