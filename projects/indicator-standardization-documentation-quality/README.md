# Bamboo TA — Indicator Standardization & Documentation Quality

The scope is the full public registry on dev. At this review 421 names
resolve to 419 implementations in 414 modules. The two alternate names
are `macd` and `calculate_intraday_momentum_index`. Keep both callable.

| Phase | Deliverable and check |
| --- | --- |
| A | Inventory the public registry and retain the original output hashes locally. |
| B | Preserve names, aliases, category ownership and public defaults. |
| C | Standardize Python layout and review calculation variable names. |
| D | Annotate inputs and returns and check generated type stubs. |
| E | Document purpose, formula, parameters and source context. |
| F | Explain outputs, missing rows, timing and interpretation. |
| G | Run direct examples with their shared setup. |
| H | Verify pandas accessors, argument binding and method help. |
| I | Run pipeline examples with aliases and retrieve original results. |
| J | Cover explicit frame inputs, arrays, scalars and tuples. |
| K | Check notebook discovery, signatures and alternate names. |
| L | Build the README and full reference from the browser registry. |
| M | Enforce documentation sections and execute each method independently. |
| N | Compare reviewed outputs at absolute 1e-9, relative zero and exact SHA-256. |
| O | Test dev and the isolated selective release candidate. |
| P | Maintain templates, workflow, skill and development instructions. |

Follow the [development guide](../../documentation/indicator_development.md)
for recurring checks. The baseline covers 421 direct calls and 381 calls
each via accessor and pipeline. The public route test also compares all 421 named accessors
and pipelines with direct results by exact digest on deterministic data.
It passes explicit inputs where needed and matches the SMA and EMA lengths.
The examples cover 419 complete blocks and 1,921 independently run methods. Neither successful execution nor a matching hash
certifies an independent formula or TradingView match. Keep the existing
validation levels. Keep generated logs and hash snapshots outside Git.
