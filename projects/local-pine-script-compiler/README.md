# Local Pine Script converter

Use this development tool from a Bamboo TA source checkout. It translates
supported Pine indicator calculations and signal conditions into Python
review modules with fixed input defaults. The installed wheel alone does
not include the converter. No account, external compiler or network
connection is needed for conversion.

[Current limits and v4 handoff](V4.md) · [Verification](../pine-compiler-verification-framework/README.md) · [Validation levels](../../documentation/validation_levels.md)

## 1. Connect the local database

Run the following Bash or zsh examples from the repository root in an
environment with [development dependencies](../../documentation/Development-Tools.md)
installed. Activate the existing environment if applicable. Replace the
example path with the absolute path to your existing SQLite database.

```bash
source .venv/bin/activate
export ARCHIVE="/absolute/path/to/pinescripts.db"
test -r "$ARCHIVE" && python tools/pine_compiler.py convert --help
```

The Python driver uses SQLite in read-only mode. Pass `--archive "$ARCHIVE"`
explicitly or export ARCHIVE once per terminal session. A bare .pine file
and the archive's conversions table are not input formats for this command.
Do not place the database, private paths or generated candidates in Git.

## 2. Find an indicator

The following query uses the SQLite command-line utility. Replace the
search phrase inside the percent signs. It lists the canonical revision
that the converter will actually read.

```bash
sqlite3 -readonly -header -column "$ARCHIVE" <<'SQL'
SELECT s.id AS script_id, v.version_id, v.name, v.pine_version, v.license
FROM scripts AS s
JOIN script_versions AS v
  ON v.script_id = s.id AND v.version_id = s.canonical_version
WHERE s.kind = 'indicator' AND v.name LIKE '%Double Simple Moving Average%'
ORDER BY s.id LIMIT 20;
SQL
```

Use **script_id** for conversion. For example, the reviewed database has
Double Simple Moving Average at ID 119. Squeeze Momentum by LazyBear has
script ID 56992 and revision 116617. Supply 56992, never 116617 as its ID.
Check the name, version and license on your own snapshot. An empty result
can mean that the name differs or that the record is a strategy or library.
Only canonical indicators are selected. No database rows are written.

## 3. Convert one script

```bash
review=$(mktemp -d)
python tools/indicator_baselines.py compare --write-hashes "$review/before.json"
python tools/pine_compiler.py convert --archive "$ARCHIVE" --script-id 119 \
  --validate --report --hashes "$review/before.json"
python tools/indicator_baselines.py compare --check-hashes "$review/before.json"
```

Read the conversion exit code immediately after the conversion if scripting
this workflow. The last line has its own exit code. The converter also
checks baselines before and after each command. Without --hashes it creates
a temporary reference for that invocation. Signal extraction is on by default.
Add --benchmark for runtime measurements after reviewing correctness.

The first printed directory is private and unique per conversion. It lives
under `projects/pine-compiler-correctness-reliability/local/`. Inspect
`conversion_report.html` for the decision, `plan.json` for outputs and
omissions, `usage.txt` for fixed inputs, and `validation.html` for evidence
when requested. A blocked conversion may have only a conversion report.

| Exit | Meaning for an individual conversion |
|---|---|
| 0 | Completed, possibly without validation. Check the report before use. |
| 1 | Partial output or open validation. Review omissions and missing evidence. |
| 2 | Blocked conversion, failed validation or failed benchmark. Investigate before use. |

For the reviewed ID 119 the converter printed `CANDIDATE OPEN V2`. Its
five mapped columns passed the mathematical check. The separate external
comparison remains open. ID 56992 produced `CANDIDATE FAIL V0` with
PineTS 0.13.2. The direct validator retains the raw first-range difference.
See the [reviewed interpretation](../pine-compiler-verification-framework/README.md#reviewed-outcome).
A level for an existing library function never transfers to a new candidate.

## 4. Run a reviewed candidate

Inspect the generated source and rights first. Set CANDIDATE to the exact
directory printed by the conversion. The example uses the bundled Bitcoin
fixture and the generated function for ID 119.

```bash
export CANDIDATE="projects/pine-compiler-correctness-reliability/local/119-REPLACE_ME"
python -m pytest -q "$CANDIDATE/test_pine_119.py"
python - <<'PY'
import os
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(os.environ["CANDIDATE"]).resolve()))
from pine_119 import pine_119

bars = pd.read_json("bamboo_ta/data/BTC_USDT-1d.json")
bars.columns = ["timestamp", "open", "high", "low", "close", "volume"]
bars.index = pd.to_datetime(bars.pop("timestamp"), unit="ms", utc=True)
result = pine_119(bars.open, bars.high, bars.low, bars.close, bars.volume)
print(result.tail())
PY
```

For another ID use the generated names in usage.txt. Supply aligned, finite
OHLCV series in chronological order. Inspect missing warm-up values, marker
presence, confirmation times and every dropped dependency. The converter
does not register or publish an indicator. Follow the [indicator guide](../../documentation/indicator_development.md)
for independent evidence and integration. Order simulation, arbitrary dynamic
history, complex state and multiple timeframes require separate review.

## 5. Scan the archive

```bash
python tools/pine_compiler.py survey --archive "$ARCHIVE" --workers 4
python tools/pine_compiler.py trial --archive "$ARCHIVE" --workers 4
```

Survey performs static analysis. Trial additionally evaluates supported
graphs on three fixtures, checks optimization and looks for timing leaks.
Workers range from 1 to 8. Open survey.html or trial.html under the same
local directory. Inspect review.csv and trial.jsonl for individual results.
Each new survey or trial replaces its own files. Save a private snapshot
before repeating it. The bulk trial does not execute arbitrary archive code.
Use `python tools/pine_compiler.py pilot --archive "$ARCHIVE"` for the eight
pinned archive conversions. The [ten-case V3 engine pilot](../../documentation/validation_levels.md#reproduce-the-v3-analytical-pilot)
is a separate check of registered Bamboo TA functions.

## Compare a future compiler

Use the frozen local v3 trial where available. On a fresh checkout without
that private file, first run a trial on unchanged v3 and copy trial.jsonl
to a private location. Point PREVIOUS there and keep the database unchanged.

```bash
PREVIOUS=projects/native-tradingview-compiler-verification/local/v3-trial.jsonl
python tools/native_pine_trial.py --archive "$ARCHIVE" --workers 4 \
  --previous "$PREVIOUS" --hashes "$review/before.json"
```

Read comparison.json in the new archive directory. Investigate lost
candidates, changed signals and missing evidence before considering an
upgrade. The [reliability guide](../pine-compiler-correctness-reliability/README.md)
explains direct plot compatibility. Keep raw exports and reports local.
