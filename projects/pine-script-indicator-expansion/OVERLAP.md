# Pine coverage and future implementations

The table below is historical. [Expansion 004](../pine-script-indicator-expansion-004/README.md)
adds 31 reviewed mappings, bringing the archive map to 114.
[Expansion 005](../pine-script-indicator-expansion-005/README.md) adds another 40 for a total of 154.
Regenerate the local comparison before using it as a new selection queue.

This review compares 51,944 canonical indicator scripts with 350 public
Bamboo TA functions after Expansion 003. The original 267-function screening
is preserved. A reusable building block does not establish a matching output.

## Implementation queue

[Decisions and revision hashes](future.csv) retain six compositions and four
variants. The 13 previous priorities
are among the 25 ports in [Expansion 002](../pine-script-indicator-expansion-002/README.md).
See its [complete mapping](../pine-script-indicator-expansion-002/sources.json)
for the other twelve. A pinned implementation does not imply native verification.

## What already exists

In addition to Expansion 002 and [Expansion 003](../pine-script-indicator-expansion-003/sources.json), the six earlier ports are Squeeze Momentum (56992), ATR Percentile Rank
(19555), Chandelier Exit (108862), Cumulative Volume Delta (64037),
Bollinger Bands %B and width (2862) and Schwager Volatility Ratio (117355).
This count covers explicit source mappings only. It excludes historical
functions without a verified archive revision. See the generated counts in `local/overlap_by_function.csv`.
A script may point to several functions, so column totals can exceed script counts.

| Primary status | Scripts | Interpretation |
|---|---:|---|
| ported | 83 | Existing project mapping, exact revision and source hash |
| compose / variant | 10 | Six compositions and four close variants, see decisions |
| source_link | 3 | Same TradingView publication ID, version unconfirmed |
| direct_plot | 12 | A traced single plot calls SMA, EMA or RSI |
| same_title | 720 | Normalized function name or alias matches the entire title |
| family_review | 10,945 | Title contains a known family name |
| components_only | 25,124 | Recognized input calculation or helper |
| related_only | 2,925 | Indirect algorithmic relationship |
| unresolved | 8,556 | No sufficient match under these rules |
| visual_review | 3,444 | Historical drawing-only screen |
| quarantine | 122 | Archive quality hold |

Only one primary status is counted per script. Historical visual and quarantine
holds take precedence over title matching. Titles, publication links and
simple plots are leads. Verify parameters, smoothing, initialization, missing
values, output mapping and signal timing before claiming equivalence.
Unresolved scripts can still duplicate existing calculations.

## Reproduce and inspect locally

Keep the existing local inventory and compiler trial. From the repository
root run the following command with ARCHIVE pointing at the SQLite file.

```bash
python projects/pine-script-indicator-expansion/overlap.py "$ARCHIVE"
```

The script opens SQLite read-only and checks each canonical revision and
source digest against both local inputs. It refreshes the ignored files `local/overlap_by_function.csv`
and `local/overlap.csv` in this project. Filter by
`action` for the queue or by `bamboo_matches` for related public functions.
Source text stays in the archive.

For additional research, 844 rows have action `review` and 10 related rows
have `review_group`. These come from the component, related and unresolved
pools. Each group uses a traced projection or falls back to a structure
hash. The first eligible inventory row leads the group. Repeated keys are
retained because they can hide parameter or timing differences.

The shortlist and research queue require an OHLCV candidate, matching source
selection, no timing hold, MPL-2.0 metadata with a license header, a consistent
local compiler trial with zero omissions and a value, marker or alert.
This filter excludes some potentially useful scripts. Compiler consistency
alone cannot verify native TradingView results. Keep the final decision
manual, record the revision and hash, then rerun the comparison. Move a
completed item from the queue to the pinned port mappings when registered.
