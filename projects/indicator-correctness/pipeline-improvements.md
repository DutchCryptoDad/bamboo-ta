# IndicatorPipeline verification

## Dependencies and repeated indicators

Resolve required Series inputs from the signature and any explicit column
mappings. Run available configurations in batches, then resolve deferred
calls against the newly available columns. This supports generated names
such as RSI_14 and explicit aliases. Cycles between explicit aliases are
diagnosed when progress stops. Unknown output names cannot always be
inferred statically and are reported as missing columns.

Aliases rename appended Series or prefix DataFrame columns. Raw results
retain their original names and tuple components. Retrieval by occurrence
counts configurations of the same name from zero, including failed calls.
A new run, addition, removal or clear resets prior results. Execution logs
record both declaration position and alias. Output columns follow declaration
order even when a producer runs first.

The [tests](../../tests/test_api_contracts.py) cover failed workers, a
simulated timeout, partial collection, conflicts and dependencies. A separate
macOS Jupyter check executed a two-worker pipeline with RSI(7), SMA(10) of
that RSI and RSI(14). Its result matched sequential execution exactly.
Linux was not exercised. A timeout reports the failure and requests
cancellation. Running processes can still finish during executor shutdown.

## Memory and transport

Instead of a full frame per task, each worker gets the indicator name,
the bound Series and the requested settings. A run uses one process pool,
at most one batch of worker arguments at a time and a single concatenation
at completion. Raw results are retained for retrieval. Explicitly supplied
large arguments still count toward transport. There is no cross-run cache.

### Local comparison with 9a4b240

One fresh Python 3.14 process per case on macOS, pandas 2.3.3, NumPy 2.3.3,
5,000 rows and 100 float64 columns from NumPy default_rng(42). The first
column was close. Each run calculated RSI periods 5 through 24 and matched
all 20 direct results exactly. Parallel runs used two workers, including
startup and shutdown.

| Mode | Seconds | Sampled parent RSS increase (MiB) | Peak sum of child RSS (MiB) |
| --- | ---: | ---: | ---: |
| Previous sequential | 0.1530 | 159.45 | 0 |
| New sequential | 0.0495 | 4.47 | 0 |
| Previous parallel | 2.5185 | 212.80 | 359 |
| New parallel | 2.2668 | 0.75 | 343 |

The sum of individually pickled task arguments dropped from 80,026,280 to
812,860 bytes. This estimates argument size and excludes transport headers
and returned data. RSS samples taken roughly every two milliseconds may
miss peaks and include shared pages in multiple processes. Treat timings
and memory as observations for this workload. For small, fast indicators
the sequential path remains preferable.
