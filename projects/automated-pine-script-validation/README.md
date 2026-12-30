# Bamboo TA — Automated Pine Script Validation

This development project replays one reviewed study, Squeeze Momentum,
against three datasets. It can index the complete indicator archive without
executing the other scripts. No Pine runtime is a Bamboo TA dependency.
No account, chart upload or TradingView export is required for local runs.

## Run locally

From the repository root with the Bamboo TA development interpreter active,
set ARCHIVE to the path of a local pinescripts.db. For a prepared checkout run

```bash
python tools/validate_pine.py --archive "$ARCHIVE"
```

Open `projects/automated-pine-script-validation/local/run/index.html`.
The default run replaces the previous local results. Use a fresh `--output`
directory to retain experiments. Only accept a completed summary from the
current run. A runtime exception means the run is incomplete.

- Exit 0 means every mapped local case passed.
- Exit 1 with a completed summary means at least one check remains open.
  A constant signal cannot establish correct transition behavior. Numeric
  reference precision is left unknown unless independently established.
- Exit 2 with a completed summary means a numeric, signal or timing difference.
  The original archive replay currently produces this outcome. Never suppress
  it by changing the profile or dropping the first rows.

Baseline comparison and an exact SHA-256 snapshot run before and after the
pilot. For existing calculation changes, capture the snapshot before editing
and pass `--hashes "$review/before.json"`. For new or corrected formulas
follow the [candidate procedure](../../documentation/indicator_baselines.md)
before using the current manifest. This runner never updates baselines.

## One-time setup

Use Node.js and a Python version supported by PyneCore. Tested with Node
26 and Python 3.14. Run in a new checkout or use a new isolated environment.
The first command group installs development tools locally. The catalog
command fetches three public metadata tables with pinned SHA-256 digests.
It reads the SQLite database in read-only mode. No source is sent upstream.

```bash
project=projects/automated-pine-script-validation
mkdir -p .pine-env
cp "$project/package.json" "$project/package-lock.json" .pine-env/
npm ci --prefix .pine-env --ignore-scripts --no-audit --no-fund
python -m venv .pine-env/python
.pine-env/python/bin/python -m pip install pynesys-pynecore==6.18.1
python tools/pine_catalog.py --archive "$ARCHIVE" --download
```

Use `--pinets` for an existing pinets package directory and `--pyne-python`
for another isolated interpreter. Use `--refresh-catalog` after archive
changes to rebuild the index from the cached metadata. Use `--catalog` to
select another local index. Keep reports, datasets, environments and the
index out of Git.

## Phases and evidence

| Phase | Implementation |
|---|---|
| A | [PineTS](https://github.com/LuxAlgo/PineTS) 0.13.2 runs reviewed Pine v6 with an in-memory candle feed via [Node](pinets.cjs). |
| B | [PyneCore](https://github.com/PyneSys/pynecore) 6.18.1 runs an [independent manual port](pyne_squeeze.py) in a separate process. [PyneComp](https://pynesys.io/compiler/) is a separate compiler service. This workflow avoids uploading source and does not require the service. |
| C | [Catalog tool](../../tools/pine_catalog.py) joins the canonical source bytes, TradingView IDs and citations to the public measurement tables. |
| D | 1,200 deterministic OHLCV rows, 320 synthetic hourly candles with quiet periods and gaps, and 1,500 historical BTC/USDT daily candles from the bundled fixture. |
| E | [Reviewed mapping](squeeze_momentum.json) selects archive ID 56992 and version 116617. The driver verifies source bytes before execution. A separately hashed numeric study provides a diagnostic replay. |
| F | Compare every Bamboo column, raw histogram values, missing rows, sparse zero markers and three exact states. Reject missing or additional reference plots and changed timestamps. |
| G | Truncate each series and perturb the future at three cuts. Rerun both sides on each input and check the prefix under strict regression rules. This samples closed bars only. |
| H | [Profiles](../indicator-validation-framework/README.md#validation-profiles) govern scalar mathematics, external engines and strict regression. |
| I | The HTML summary links to individual chart reports, machine-readable manifests and difference CSVs. Local duration and Python allocation peaks are diagnostics only. |
| J | Compare default and alternate parameters using [independent scalar mathematics](../../tools/squeeze_reference.py), plus default PineTS and PyneCore replays. |
| K | [Repository guidance](../../AGENTS.md), [skill](../../.agents/skills/bamboo-ta/SKILL.md) and [development guide](../../documentation/indicator_development.md) describe the review workflow. |

## First local run

| Comparison | Synthetic | Wave | BTC/USDT daily |
|---|---|---|---|
| Scalar defaults | PASS | PASS | PASS |
| Scalar alternate | OPEN | PASS | OPEN |
| PineTS archived | FAIL | FAIL | FAIL |
| PineTS explicit previous close | OPEN | OPEN | OPEN |
| PyneCore | OPEN | OPEN | OPEN |

The alternate calculation uses BB 11/1.1 and KC 7/1.2 with high-low ranges.
Two datasets had no squeeze-off transition for those settings. The wave
fixture provides that counterexample. External precision was not attested.
The largest observed momentum difference across all comparisons was
7.74e-11 or less. All 180 sampled timing checks passed. The baseline
checks matched 268 direct calls, 228 accessor calls and 228 pipeline calls.

The pinned tables linked 31 of 51,944 archived indicators by source hash,
284 by ID only and 112 by citation only. The remaining 51,517 were unlinked.
These mutually exclusive counts prioritize hashes over IDs and citations.
No candidate was marked verified from catalog evidence alone.

## Interpretation

The archived study uses ta.tr. PineTS seeded the first true range with
high minus low even though there was no previous close. On candle 20 the
archive replay therefore reports a channel state while Bamboo reports neutral.
The [explicit reference](../pine-script-indicator-expansion/popular-tradingview-indicators/squeeze_momentum.pine)
requires the previous close. PyneCore uses ta.tr(False). Keep the original
comparison visible alongside those diagnostics. The controlled replay is not
a substitute for the archive study. Numeric agreement does not establish
visual equivalence or native TradingView verification.

Catalog attribution: [PyneSys, Pyne in the Wild](https://github.com/PyneSys/pyne-in-the-wild/tree/99886304e87d538b3d3206fb774d64ad6a25b90f),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The local index
selects and joins measurement fields. [The LazyBear report](https://wild.pynesys.io/scripts/squeeze-momentum-indicator-lazybear-nqQ1DT5a)
concerns another source hash. An ID or a citation alone proves no numerical
equivalence. Even identical source bytes do not certify a Python port.

### Reading the startup diagnostic

The JSON summary records `startup_diagnostic` beside each raw result. The
HTML report shows the same explanation. It is specific to the pinned
PineTS 0.13.2 archive, a neutral flag and one channel flag changing only
at zero-based row 19, passing timing checks, and corresponding mathematical,
explicit and PyneCore controls. The mathematical result must pass. Open
external precision remains open. Missing controls or a later disagreement
must be investigated separately.

The archive comparison still returns exit code 2 on a difference. Read
the diagnostic and the separate regression outcome before deciding whether
the library calculation changed. Never shift events to remove this difference.

## Extend the pilot

Review source, rights, dependencies, inputs and runtime capabilities first.
Add an ID, version, SHA-256 and complete plot mapping. Supply independent
mathematics and a reviewed Pyne script, then register the cases in
[the driver](../../tools/validate_pine.py). Include boundary tests and monitor
all unmapped outputs. The current feeds support single-series timelines with
regular UTC bars. Multi-symbol requests and intrabar behavior need separate
evidence. Subprocesses use temporary directories and timeouts. They are not
a security sandbox. Never run unreviewed archive code or automatic conversions.
