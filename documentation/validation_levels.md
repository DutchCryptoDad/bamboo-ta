# Indicator validation levels

A level describes the strongest continuous chain of evidence for **one
implementation, output set and parameter configuration**. A profile defines
a numerical comparison budget. The [validation framework](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-validation-framework/README.md)
explains how to produce individual reports. Local evidence remains private.

| Level | Additional evidence | Intended use |
|---|---|---|
| V0 | Converted candidate, no verified technical result | Inspection |
| V1 | Technical execution, schema and closed-bar prefix and changed-future checks | Experiments |
| V2 | Independent mathematical reference for all outputs | Research backtests and minimum for a new indicator |
| V3 | Independent engine with identified source and sufficient precision | Extended backtests |
| V4 | TradingView CSV, complete history, closed bars and a review bound to the exact manifest | Native confirmation for the reviewed settings |
| V5 | Exact independent entry, exit and position history plus strategy causality checks | Production candidate for that strategy and dataset |

All levels are cumulative. A standalone report displays only what that
report establishes. A separate external comparison may therefore show V1
even when every value matches. Combine evidence to establish higher levels.
An unconverted blocked source has no level. A generated candidate starts at
V0. The converter records up to V2 in conversion_report.json. Repeat the
checks for the registered implementation before relying on its level.

## Reproduce the minimum check

Run from the repository root. Keep the validation output under the ignored
local directory. Choose a fresh directory for each review.

```bash
local=projects/indicator-validation-framework/local
mkdir -p "$local"
run=$(mktemp -d "$local/levels-XXXXXXXX")
python tools/validation_pilot.py --output "$run"
formula="$run/analytical/simple_moving_average/manifest.json"
python tools/validation_levels.py "$formula" --require V2
```

The command prints the attained level, evidence present, missing stages,
failed sources and eligibility flags as JSON. Exit 0 means the requested
minimum was met. Exit 1 means insufficient evidence. Exit 2 means invalid
input or failed verification. The default minimum is V2. A failed submitted
comparison blocks approval even when other sources match. Retain all
applicable reports, including discrepancies. Never select only passing runs.

The command checks the current implementation, validator and baseline
manifest fingerprints. Regenerate older reports. Use identical explicit
parameter and input bindings for every stage. Different markets can supply
separate evidence for a configuration. V5 requires the exact reviewed
TradingView input and row count. Never generalize the level to other
settings, an entire catalog or another strategy.

## Assemble independent evidence

1. Produce a mathematical dossier with the pilot, the reviewed scalar
   least-squares reference, or a separately implemented oracle identified
   by provider `Independent formula` and its source SHA-256 in `oracle`.
   Inspect independence and attribution during review.
2. Add a matching versioned PineTS or PyneCore dossier from the automated
   validator, or the reviewed PineTS wave archive. A live engine needs the
   runner hash, study hash and successful reference timing tests. The
   binary transport digest alone cannot establish decimal precision.
3. Generate an external TradingView dossier with `--drop-last`. Verify
   the actual chart, version, settings, seed, first available candle,
   timestamp alignment and precision. Copy the
   [review template](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-validation-framework/review-template.json)
   into the local directory. Populate the review, including the SHA-256
   of the unchanged manifest file, and resolve outstanding findings.
   Record visual inspection separately. A CSV label cannot prove origin.
4. For V5, use a trusted strategy callable from the local backtest project
   and an independent time-indexed reference with columns `entry`, `exit`
   and `position`, in that order. Entry and exit are binary. Include
   transitions in every column. Use the same closed OHLCV bars, index
   and precision as the V4 run. Choose valid cuts around decision boundaries.
   The following Python fragment assumes those inputs are already loaded.

```python
import json
from pathlib import Path
from tools.validate_tradingview import save_json, sha
from tools.validation_levels import strategy_evidence

native = json.loads(Path(native_manifest).read_text())
result = strategy_evidence(
    native, bars, reference, run_strategy,
    sha(Path(strategy_file)), sha(Path(reference_file)), cuts,
)
save_json(Path(strategy_report), result)
```

Set the shell variables below to the corresponding local files. The first
three are individual manifest files. The last two are the review and
strategy JSON files.

```bash
python tools/validation_levels.py "$formula" "$engine" "$native" \
  --review "$review_json" --strategy "$strategy_json" --require V5
```

Evidence files are trusted local review inputs. The command never executes
strategy code from JSON. Inspect provenance, confirm the strategy uses
the specified indicator and review source digests independently. V5 covers
the supplied strategy events and tested cuts. It does not certify intrabar
fills, fees, live execution, returns or profitability.

## Preservation rules

Use the [baseline workflow](indicator_baselines.md) and the existing three
profiles. Keep absolute 1e-9 and relative zero for regression and mathematical
comparisons. The external budget is 1e-8 + 1e-10 times the absolute reference.
Only new continuous outputs in initial mathematical or external comparisons
may use the four-decimal truncation rule. Require exact event values,
timestamps and missing positions. Partial outputs, excluded history,
unknown precision, constant event flags and absent overlap cannot establish
the corresponding independent stage. Existing baselines and hashes retain
their protection. Levels never authorize publication or baseline replacement.

## Reproduce the V3 analytical pilot

Use the [isolated PyneCore environment](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/automated-pine-script-validation/README.md#one-time-setup)
with pynesys-pynecore 6.18.1. Only the local Python environment is needed.
The V3 pilot requires no archive, Node.js, remote compiler or uploaded study.
It is an optional development check outside the installed library.

```bash
review=$(mktemp -d)
python tools/indicator_baselines.py compare --write-hashes "$review/before.json"
python tools/validation_engine_pilot.py --hashes "$review/before.json"
```

The command creates a new local directory and prints its path. It checks
the snapshot before the run and after each of the ten configurations.
Set `run` to the printed directory to recheck one pair of manifests.

```bash
name=double_macd_x
python tools/validation_levels.py "$run/analytical/$name/manifest.json" \
  "$run/pynecore/$name/manifest.json" --require V3
```

Read `levels.json` in the run directory for cumulative results and
`index.html` for individual reports. A single external report lacks
the mathematical stage and can display V1. Only the combined assessment
establishes V3. The pilot checks the same 43 outputs across the same ten
analytical configurations, with no excluded history. The separate default
controls are outside this V3 claim. Double MACD X enables all four optional
signals through the three switches, Supertrend uses length 10 and Nadaraya
Watson Smoothers uses lookback 40.

The [independent PyneCore port](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/automated-pine-script-validation/pyne_pilot.py)
runs in a separate interpreter on the supplied candles. It explicitly models
Bamboo's first-price EMA, normalized RSI changes, rolling ATR with partial
initial windows, trailing Supertrend bands and confirmed fractals. Its
precision control and unrounded close series must survive every replay.
Continuous comparisons use the existing external profile with 12 decimal
places declared for transport. This does not guarantee 12-place accuracy
of intermediate calculations. Events and missing positions must match
exactly. Both sides are rerun on truncated histories and changed future
candles. A pass establishes agreement with this port on these inputs.
TradingView and strategy evidence remain separate stages.
