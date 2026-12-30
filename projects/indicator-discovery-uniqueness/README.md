# Bamboo TA — Indicator Discovery & Uniqueness Framework

This dev-only project prioritizes formula review. It does not register indicators,
certify TradingView parity or evaluate trading returns. See the [original screening](../pine-script-indicator-expansion/OVERLAP.md)
and [validation levels](../../documentation/validation_levels.md).

## Offline workflow

From the repository root, use the development Python environment. Set
`ARCHIVE` to the Pine SQLite database and `MARKETS` to the folder containing
BTC_USDT-1d.json, ETH_USDT-1d.json and BTC_USDT-4h.json. Each JSON row must
contain UTC milliseconds, open, high, low, close and volume. Keep the existing
local inventory and v3 trial in their original projects. Use a fresh temporary
directory for regression snapshots. Review and retire any previous local
index before rerunning. Existing outputs are never overwritten.

```bash
review=$(mktemp -d)
project=projects/indicator-discovery-uniqueness
python tools/indicator_baselines.py compare --write-hashes "$review/before.json"
python tools/discover_indicators.py --archive "$ARCHIVE" --markets "$MARKETS" --workers 5 --output "$project/local/discovery.json"
python "$project/browse.py"
python "$project/stress.py" --archive "$ARCHIVE"
python tools/indicator_baselines.py compare --check-hashes "$review/before.json"
```

Open `local/index.html` in a browser. Select a decision, search by archive
ID, family, title or component and expand a row to inspect the evidence.
The initial cohort filter restores the first verdict. Detailed comparisons
include peers from the complete pool. Keep the private working index and
browser local. Discard the temporary snapshot after successful verification.
No network, external compiler or archive source execution is required.

## Selection and evidence

1. Recheck canonical revision and SHA-256 against the inventory and frozen
   compiler trial. Classify against the current registry and pinned mappings.
   Include only component, related or unresolved OHLCV candidates with matching
   selection, no timing hold, MPL-2.0 metadata and a matching license notice.
   Confirm rights individually before reuse. Group the first cohort by traced
   projection or structure and require a consistent prior trial without omitted
   outputs. Process the remainder once, then recompute peer comparisons.
2. Keep the source, structure, semantic group and compiled graph identities
   distinct. A graph digest includes version, ordered instructions and output
   nodes. It is not a proof of mathematical equivalence. Treat the archive's
   research value and priority as metadata only. Record blocked and partial
   plans separately. Never silently substitute missing calculations.
3. Drop the final input candle. Check 1,500 contiguous bars per market.
   Require exact default outputs with and without compiler optimization.
   At bars 750 and 1,200 require exact history on prefixes and after modifying
   later prices and volumes. These probes cannot rule out every timing issue.
   Runtime is median elapsed milliseconds for one local evaluation per market,
   excluding compilation. It is a screening measurement, not a benchmark.
4. Compare the last 600 bars per market against aligned, default, closed-bar
   Bamboo outputs, raw OHLCV and other scripts. Exclude the script itself.
   No filling, time shifting or threshold-based equality. Record exact sample
   matches separately. Dense continuous channels need ten distinct values
   per market and varying differences. Binary events require at least ten
   active and inactive observations per market. Exclude ambiguous markers,
   sparse outputs and constant channels from the relevant comparisons.
5. For continuous outputs calculate Pearson correlations for levels and
   first differences, allowing a consistent inverse relation. Take the
   smaller absolute correlation, or zero when signs disagree. For binary
   events use same-bar intersection over union. For each pair use the
   weakest market, then find the strongest reference and peer. Report
   per-market direction agreement or exact event mismatches. Compare the
   selected reference within trailing 30-bar return regimes below −5%,
   within ±5% and above +5%. Require 30 changes or five union events per
   regime. Missing regime evidence stays null. These diagnostics do not
   determine the ranking.
6. For previously consistent scripts try one simple positive integer window
   increased by approximately 20% in memory. Skip constrained or ambiguous
   declarations. Recompile and compare the altered output against default
   banks. Do not infer stability across an entire parameter range.
7. Apply holds and prior compiler failures first. Retain exclusions per
   channel. Exact matches require all compared sample values to agree.
   Likely overlap requires all outputs to score at least 0.95 against
   references. Select the output with the lowest maximum reference and peer
   similarity. Flag close peers at 0.95. Flag mixed evidence at 0.80 for
   this output or its supported variant. Require clean timing metadata
   and a measured response to the parameter probe for priority review.
   Thresholds are triage choices, separate from the 1e-9 regression tolerance.

## Reviewed run with 350 Bamboo functions

All 51,944 archive revisions matched. The first 844 are included in the
5,600. The second pass adds 4,756 scripts. Daily data covers December 2018
through January 2023 and four-hour data covers April 2024 through January
2025. Markets have different histories and shared crypto exposure.

| Outcome | First cohort | Full pool |
|---|---:|---:|
| Replayed on all three markets | 844 | 1,190 |
| Partial plan | 0 | 1,934 |
| Blocked | 0 | 2,392 |
| No target channel | 0 | 84 |
| At least one comparable output | 799 | 1,022 |
| Comparable alternate window | 391 | 394 |
| Priority review | 32 | 31 |

The last three rows overlap earlier rows. Of 350 references, 308 provided
usable channels. The 42 exclusions include utilities, missing bindings,
sparse signals and incompatible return types. The bank includes 691 continuous
and 132 binary channels including raw data. The wider comparison measured
3,138 continuous and 770 event channels. There were 1,167 distinct compiled
graph digests across 1,190 replays. A previous incomplete trial prevents
promotion even if newer market data yields a comparable series.

| Decision | Scripts |
|---|---:|
| Compiler review | 4,724 |
| Hold | 23 |
| Incomplete outputs | 207 |
| Insufficient data | 46 |
| Exact sample match | 23 |
| Likely overlap | 95 |
| Close peer | 167 |
| Mixed | 88 |
| Timing review | 144 |
| Parameter review | 52 |
| Priority review | 31 |

## Formula review of the 31 priority candidates

Review the archive revision before implementation. Defaults alone can make a
common calculation appear different. The following groups are manual research
decisions based on the source formulas. They cover all 31 IDs exactly once.

| Review route | Archive IDs | Reason |
|---|---|---|
| Investigate first | 5123, 82335, 86713, 121287, 124740 | Peak dispersion envelope, Bollinger–Keltner distances, relative dispersion deviation, rolling close-location volume split, and spread volatility signals |
| Investigate assumptions | 1145, 3377, 3470, 5211, 131327 | Ratio extremes, combined lag strengths, range subdivisions, fee-dependent grid spacing and volatility breakouts require a clear output contract |
| Define flat-price behavior | 1420, 82741, 123345, 129482, 133168, 95954 | Investigate zero ranges, dispersion and normalization before any port |
| Prefer composition or existing parameters first | 251, 1477, 4838, 31958, 58899, 81152, 92308, 96783, 99178, 110599, 113764, 115507, 121536, 129799, 135798 | Split volume averages, volume thresholds, turnover, oscillator crossings, wick totals, ROC differences, band alerts and range transforms |

The stress check inspects the final 50 focus values after 600 flat bars,
zero-volume bars, and recovery after 150 flat zero-volume bars in a synthetic
series. Six flat cases above were non-finite. No failures appeared for zero
volume alone or after recovery. Missing values may be intentional. The SRI
formula also divides by mean return, so inspect near-zero denominators.
Before choosing any port, compare matched parameters and equivalent
compositions, verify missing-value behavior and attribution, then independently
validate the formula and exact event timing. No count here estimates profit
or the total number of unique indicators in the archive.
