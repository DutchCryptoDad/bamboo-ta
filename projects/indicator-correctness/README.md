# Indicator correctness and backtest safety

This project tracks the [16 findings](issue-inventory.md) from the audit of
`dev` at `f5b509c`. The [index tests](index-compatibility.md) cover the original utility fixes
and the wider 251-function screen. The [availability review](lookahead-audit.md)
covers 4.1–4.8. The [API tests](../../tests/test_api_contracts.py) cover 4.11–5.3,
including examples, append safety and dependent calculations. See the
[pipeline measurements](pipeline-improvements.md) for scope and limitations.
A passing output hash establishes compatibility for one input and configuration. It cannot
establish that a formula is correct or that an output was available at bar close.

## Evidence required to close a finding

1. Reproduce the problem against the identified revision. Record inputs,
   parameters, index, versions, affected columns and expected behavior.
2. Establish expectations independently using hand calculations, invariants
   or a named implementation with a recorded version, backend and settings.
   Document meaningful differences between sources.
3. Add a test that fails before the fix and passes afterwards. For time-dependent
   behavior, test both appended candles and a modified future suffix.
4. Follow the [baseline workflow](../../documentation/indicator_baselines.md).
   Save hashes before edits and compare after each indicator. Keep absolute
   tolerance `1e-9`, relative tolerance zero and exact checks for names, index,
   missing positions and discrete signals. Review intentional corrections
   separately. Never replace expected values just to pass the suite.
5. Run the focused tests and `./release-check.sh`. Update the inventory with
   evidence and any limitations. Keep historical plotting behavior available
   when a separate signal variant is needed.

## Recheck the audit

From the repository root in a development environment, run

```bash
python -m pytest -q tests/test_indicator_availability.py tests/test_utility_index_contracts.py tests/test_api_contracts.py
python tools/indicator_baselines.py compare
```

See [index evidence](index-compatibility.md), [external comparisons](reference-validation.md),
[historical availability](lookahead-audit.md), [parameter and example checks](parameter-audit.md)
and [pipeline requirements](pipeline-improvements.md).
