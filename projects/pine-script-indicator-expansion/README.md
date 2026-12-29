# Bamboo TA — Pine Script Indicator Expansion

This project screens the indicator archive against Bamboo TA 202612 at
`4f79dc8` on dev. It covers discovery and prioritization (A–F). Those phases
covered screening only. Implementation and validation progress is recorded
separately below.

## Current coverage and implementation queue

See the [350-function comparison](OVERLAP.md) and [future implementation markers](future.csv). Use this queue for new
ports after [Expansion 001](../pine-script-indicator-expansion-001/README.md),
[Expansion 002](../pine-script-indicator-expansion-002/README.md) and
[Expansion 003](../pine-script-indicator-expansion-003/README.md).
The original screening and its priorities below remain historical.

## Implementation projects on dev

The screening above is a historical snapshot. These four tracks use its IDs
as research leads. A matching title does not establish formula or reuse rights.

| Track | First deliverable | Status |
|---|---|---|
| [Popular TradingView Indicators](popular-tradingview-indicators/README.md) | LazyBear Squeeze Momentum | Implemented, native chart verification pending |
| Existing indicator compatibility | Supertrend (7349), Williams Vix Fix (21993), UT Bot (27441), WaveTrend (31225), ADX (7063). Check seeds, price sources and event timing. | Planned |
| Smart Money Concepts | Fair value gaps (97418), order blocks (7254), market structure (76072, 14364) and session pivots (1267). Check confirmation and expiry. | Planned |
| Machine learning indicators | Volatility clustering (39415, 136059) and Lorentzian Classification (77971). Verify dependencies, training windows and deterministic initialization. | Planned |

For each item verify author, revision, dependencies and reuse terms before
porting. Follow the [validation profiles](../indicator-validation-framework/README.md#validation-profiles).
Record the first usable close, test truncated histories and changed suffixes,
and review independent evidence before adding a baseline. Preserve existing
defaults and hashes. Track source parity separately from test results.

## Where to start

1. Read [decisions](decisions.csv) for the proposed route and test for each of
   70 targets. Start with the five rows marked `first`.
2. Consult [review notes](review.csv) for the 24 highest ranked scripts.
   Nine examples support those five first choices. Seven were marked for
   composition, six as variants and two for further review.
3. Check [target counts and examples](targets.csv) and look up each numeric
   ID in [screening](screening.csv). A script can contribute multiple targets.
   The 70 rules cover 19,580 scripts. The remaining 32,364 also have individual
   assessments and are represented in the [complete review queue](backlog.csv).
4. Use [function coverage](coverage.csv) to investigate reuse and
   [summary](summary.json) for exact counts and the input fingerprint.

### Recommended order for the backtest engine

| Order | Calculation | Scripts with evidence | Example IDs | Main comparison |
|---|---|---:|---|---|
| 1 | Percentile rank | 661 | 5209, 83256, 136788 | Prior values versus inclusive ranks. Check ties and early values. |
| 2 | Bars since an extreme | 598 | 84182 | Signed offsets, equal highs and lows, and Aroon scaling. |
| 3 | Rolling correlation | 593 | 717, 84543 | Two aligned inputs instead of correlation against a time index. |
| 4 | Nearest-rank percentile | 189 | 4689, 113252 | Separate order statistics from nearest interpolation and rounded indices. |
| 5 | Rational quadratic kernel | 3 title matches | 93679 | Reuse the Neural Probability Channel analysis. Check center, bounds and weights. |

Counts describe reuse opportunities. A script can contain only one call to a
function as part of a larger calculation. The fifth item also has earlier
strategy evidence. Neither frequency nor rank estimates trading performance.

Eight follow-up subjects require stronger timing or state tests. They are
confirmed pivots, event values, bars since an event, anchored VWAP,
Chandelier Exit, adaptive trend levels, regression channels and fractal
divergence. The other routes are 22 existing functions to check first, eight
compositions and 27 open investigations. These are engineering decisions for
the observed targets, not a count of mathematically unique gaps.

### Reconciliation with the earlier strategy study

Strategy IDs below are external references. They are excluded from all archive
indicator counts. Keep their fixtures separate from the current script IDs.

| Strategy IDs | Decision |
|---|---|
| 7542, 12108 | Combine trend levels and state. Compare HLC3, the two EMA seeds and volatility with impulse trend levels. |
| 9211 | Compare a movable kernel center with the fixed-center channel. |
| 8920, 11883 | Test two successive EMAs before exposing another function. They differ from DEMA. |
| 19261 | Combine top, bottom and direction in confirmed pivots. Check divergence on the second confirmation candle for symmetric five-bar windows. |
| 12452 | Reuse ALMA with center 0.5 and sigma 6 for the mean. Retain weighted Gaussian deviation as a separate strategy-only candidate. |
| 76163 | Compose scaled Efficiency Ratio. Treat flat mature windows separately from warm-up. No probability interpretation. |
| 77932 | Compare residual error with divisor n minus two against channels 3818 and 79495. Keep 136993 separate. |
| 11241, 115074 | Rounded index differs from nearest rank. Verify half ties explicitly. |
| 10137 | Verify oldest fitted point versus latest LSMA endpoint before proposing another trendline. |
| 107466 | Preserve inclusive rank during warm-up separately from the built-in rank convention. |

## A. Inventory

The archive contains 51,944 indicators, 11,632 strategies and 458 libraries.
One canonical version per indicator was joined to selection, technical,
metadata, semantics, risk, grouping, environment and score records. The
older classification table covers only 3,700 indicators and is excluded.
All canonical sources matched their SHA-256. A separate preparation hash
differs in 104 cases marked `removed_fmz_header`. Keep them on hold.
The archive labels 39,008 candidates, 12,814 for review and 122 in quarantine.
Compilation remains unverified for every script.

The ignored local inventory retains title, attribution, source URL, original
and selected hashes, Pine version, observed inputs, defaults, output metadata,
dependencies, timeframes, risk and engine evidence. Treat these fields as
untrusted data. Do not execute expressions or publish the local inventory.

## B. Comparison with 267 public calculations

The baseline manifest must match the category exports after excluding the
mixin class. Comparison uses normalized registry names, explicit call mappings,
prior component findings, related functions and single-plot tracing.
All 267 entries are listed. A zero count means no matching evidence from that
rule. It cannot establish absence. The following are screening labels.

| Class | Count | Evidence |
|---|---:|---|
| A | 0 | Direct simple plot and matching full title |
| B | 12 | Direct simple plot under a different title |
| C | 453 | Matching full title without a flagged gap call. Parameters still need comparison. |
| D | 11,365 | Multiple mapped components without stronger variant evidence |
| E | 28,176 | Related call, title or partial component. Check for a distinct variant. |
| F | 8,372 | No mapped equivalent. Includes unresolved and potentially visual scripts. |
| G | 3,444 | Drawing-only blocker with no detected signal or indicator token |
| H | 122 | Quarantine or source failure |
| I | overlapping | Missing, conflicting or restricted rights evidence, recorded separately |

No class establishes numeric equivalence. In particular, 6,280 F rows are
on hold. Only two reached P1. Legacy syntax, custom functions, localized names
and misleading titles can create false negatives or positives. Matching an
input indicator is weaker evidence than matching a complete output.

## C. Deduplication

All 51,944 source and archive logic hashes are distinct. Archive variant keys
give 51,886 groups and structure keys give 51,445. The semantic key combines
archive family, recognized tokens, bar fields, output kinds, themes and data
context into 37,444 review groups. Each leader is the highest-ranked member.
The queue uses the leader's metadata. Individual restrictions always prevail.

Simple plot tracing expands single assignments up to 12 levels and skips
complex control flow. It yields 7,340 signatures with 6,860 distinct keys.
287 repeated groups contain 767 scripts. The signature masks strings and
comments and ignores presentation details. It cannot establish equivalent
initialization, parameter values, state or timing. Untraced rows have an empty
projection leader. No script was dropped or merged on a heuristic key.

## D. Source and candle availability

License evidence is taken from the archive and headers. There are 34,740
missing records, 740 requiring restricted-rights review and 16,464 requiring
notice and license review. No category grants reuse permission. Recheck
original publication, author, license version, attribution and permitted use
before any port. Never copy an archive implementation into a release by default.

Timing checks hold 8,210 scripts, flag 39,399 for review and leave 4,335
without detected warnings. There are 3,532 high lookahead flags and 924
lookahead reviews. Warnings cover repainting, timeframe changes, state,
intrabar information, synthetic data, backward plots and external dependencies.
A plot offset alone does not establish a future leak. Check availability at
the first knowable close using truncated inputs and changed future suffixes.

## E–F. Gap decisions and ranking

The priority queue contains 24 P1, 8,540 P2, 4,206 P3, 53 existing-function
reviews and 39,121 holds. Review the [decision table](decisions.csv) before
selecting a project. A held script may still identify an interesting idea.

The score rounds 30% of archive convertibility plus 20% of research value,
then adds 15 for engine candidate, 10 for OHLCV only, 10 for vectorization
candidate, 10 for no timing warnings and 5 for archive candidate.
Sort by tier, descending score and ascending script ID. The engine estimates
come from static archive analysis. There are no live compatibility claims.

Holds override score for G/H, engine blocks, high timing risks, preparation
mismatches and unresolved rights flags. A–C go to existing review next.
P1 requires E/F, score at least 80, technical pass, source and author,
candidate quality, OHLCV, engine candidate, no warnings and a distinctive
call or selected theme. P2 requires at least 60 and candidate or partial
engine support. Remaining eligible rows go to P3. See [the exact rules](inventory.py).

## Reproduce locally

For a read-only check of the frozen 267-function screening, run only
`python3 verify.py "$ARCHIVE"` from this directory. The private snapshot
must be available as `local/inventory.jsonl` or `local/inventory.jsonl.gz`.
The uncompressed file takes precedence. Do not regenerate the frozen
screening with a changed registry. Use a separate working copy for new scans.

Use Python 3.10+ and an offline archive snapshot. Set PINE_ARCHIVE to the
database file. Run from this directory. The scripts use the standard library,
open the archive read-only and replace their generated reports in place.
The two manually maintained decision and review files stay unchanged.

```bash
python3 inventory.py "$PINE_ARCHIVE"
python3 backlog.py
python3 verify.py "$PINE_ARCHIVE"
```

The verifier independently checks archive IDs and source hashes, local and
public rows, group leaders and sizes, aggregate counts, registry membership,
target decisions and complete P1 review coverage for this snapshot.
For future implementation follow the [development guide](../../documentation/indicator_development.md)
and [baseline workflow](../../documentation/indicator_baselines.md).
Require independent numerical references at absolute tolerance 1e-9 and zero
relative tolerance, unchanged hashes for unaffected outputs and explicit
confirmation tests. No baseline changes belong to this inventory.
