# Indicator Calculation Baselines

The baseline suite protects every public Bamboo-TA indicator from unintended
calculation or result-contract drift. It does not standardize formulas. In
particular, all source-specific ATR and True Range behavior documented in
`atr_variants.md` remains independent and is recorded in the baseline manifest.

## Artifacts

- `tests/baselines/indicator_baselines.json.gz` contains the complete expected
  values for deterministic input data.
- `tests/baselines/indicator_baseline_manifest.json` is the human-reviewable
  inventory. For each indicator it records the signature, effective default
  parameters, input binding, provenance, ATR identity, result contract,
  tolerance, digest, and accessor/pipeline coverage or reviewed skip reason.
- `tools/indicator_baselines.py` contains the deterministic input generator and the
  read-only comparator.

The compressed corpus is deterministic and contains JSON rather than Python
pickle data. The manifest provides a reviewable summary without duplicating all
1200 expected rows for every output.

## Compare current calculations

Run the normal read-only safety gate from the repository root:

```bash
python tools/indicator_baselines.py compare
```

The command compares values at `1e-9` absolute tolerance with zero relative
tolerance. NaN positions, infinities, indexes and index metadata, Series names,
DataFrame columns and ordering, tuple components, and array shapes are checked
separately. A mismatch exits nonzero and names the indicator, method, interface,
and failing position.

The comparator also verifies that signatures, effective parameters, input
bindings, provenance, ATR inventory, output contracts, and corpus digests still
match the reviewed manifest.

Direct calls are required for every registry indicator. Accessor and
`IndicatorPipeline` comparisons run wherever their OHLCV binding and output
contracts support the indicator. Every skipped interface has a reason in the
manifest.

## Check exact output hashes during optimization

Keep the same Python environment and dependencies for both runs. Before
editing an indicator, save a snapshot in a new directory. Repeat the last
command after each change.

```bash
review=$(mktemp -d)
python tools/indicator_baselines.py compare --write-hashes "$review/before.json"
# Edit the calculation here.
python tools/indicator_baselines.py compare --check-hashes "$review/before.json"
```

Both commands run the normal absolute `1e-9` comparison first. The first
writes SHA-256 digests of the current serialized outputs, keyed by indicator
and interface. It refuses to overwrite a file. The second fails on changed,
missing or extra keys and reports the affected calls. Even a difference
below tolerance can change a hash. Investigate with the same inputs and
dependency versions before accepting a change.

The manifest already stores the reviewed direct result digest for each
indicator. The temporary file also covers supported accessor and pipeline
calls in the current environment. Exact agreement applies to these inputs
and default parameters. Test other parameters and edge cases separately.

## Regenerate only after review

Normal tests never update expected data. Generation refuses to write unless the
explicit review flag and output paths are supplied:

```bash
python tools/indicator_baselines.py generate --review \
  --output /tmp/indicator_baselines.json.gz \
  --manifest-output /tmp/indicator_baseline_manifest.json
```

Review the manifest diff, the affected indicator implementations, original
sources, and calculation evidence before replacing the authoritative files. A
formula refactor must run the comparator before and after the change. Never
accept a new corpus merely to make a failing test green.

Review an existing-indicator correction with an exact allow-list:

```bash
python tools/indicator_baselines.py diff \
  --candidate-baseline /tmp/indicator_baselines.json.gz \
  --candidate-manifest /tmp/indicator_baseline_manifest.json \
  --expect-changed relative_strength_index
```

For a newly registered indicator use `--expect-added my_new_indicator` instead.
Repeat either flag for an intentional multi-indicator update. The diff command
never writes files and rejects unexpected indicators, removals, or top-level
input/schema/ATR-inventory changes. The full correction, candidate-validation,
and promotion procedure is documented under "Correct a wrong indicator or add
a new one" in `README.md`.

When an ATR/TR-dependent indicator changes, follow the additional preservation
procedure in `documentation/atr_variants.md`. Do not migrate it to a shared ATR
helper unless equivalence across warm-up, steady-state, rounding, and missing
values has been independently proven.

## Historical release checks

The [release tests](../tests/test_release_compatibility.py) run inside pytest
and the release check. The original manifest at 1.3.4 commit `550b331`
supplies the input identity and 267 result digests in
`tests/baselines/release_1_3_4.json`. The current manifest must retain those
digests except for Ichimoku, Polynomial Regression Clustering, Volumatic
VIDYA and the Get Min Max index correction. The ordinary comparison checks
the actual results against the corresponding corpus at absolute tolerance
1e-9 and relative tolerance zero. Double MACD X has an unchanged default
digest on this fixture. Its last fractal can differ on other histories.

The separate `parameters_1_3_4.json.gz` stores complete outputs from the
original functions at the same commit using their original call plans and
deterministic input. Each of the 23 aliases uses its original period or
window set to 11 (17 if 11 was the default). Tests compare both spellings
with the same saved result. Keep these historical fixtures independent of
future baseline generation. They are compatibility evidence for specific
calls, not an independent proof of each formula.

## Comparing additions across environments

For an addition or correction, keep the pre-edit hash snapshot and also
generate a review copy **before editing**. Use the same interpreter, numeric
libraries, threads and data throughout. Run the following in one terminal.

```bash
review=$(mktemp -d)
python tools/indicator_baselines.py compare --write-hashes "$review/before.json"
python tools/indicator_baselines.py generate --review \
  --output "$review/before.json.gz" --manifest-output "$review/before-manifest.json"
```

After registering a new indicator and verifying its independent expected
values, substitute its actual function name for `example_midrange`.

```bash
python tools/indicator_baselines.py generate --review \
  --output "$review/after.json.gz" --manifest-output "$review/after-manifest.json"
python tools/indicator_baselines.py diff \
  --baseline "$review/before.json.gz" --manifest "$review/before-manifest.json" \
  --candidate-baseline "$review/after.json.gz" \
  --candidate-manifest "$review/after-manifest.json" --expect-added example_midrange
```

This comparison isolates code changes from pre-existing environment drift.
Also compare the candidate against the **committed** corpus as described
above. If unrelated hashes differ, stop promotion and investigate. Reproduce
the original environment or prepare a separate review candidate retaining
every unaffected committed record. Never expand the allowlist to absorb
unrelated differences. For a correction use `--expect-changed` in both checks.

Require the final exact diff against the committed corpus, compare the
candidate with `compare --baseline ... --manifest ... --write-hashes ...`
and check every unaffected direct, accessor and pipeline hash against
`before.json`. Run the full suite with the candidate in an isolated copy
before promoting it. Preserve the frozen release references.
