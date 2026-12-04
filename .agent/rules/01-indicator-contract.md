---
trigger: always_on
---

# Bamboo-TA Canonical Contract
- **API Style:** Series-first APIs. Use `pd.Series` for single outputs; `pd.DataFrame` for multi-output.
- **Validation:** Every indicator MUST start with `verify_series()` and `get_offset()`.
- **Post-Processing:** - Series: Use `resolve_fillna` -> `apply_offset_and_fill`.
  - DataFrames: Use `finalize_dataframe`.
- **Naming:** Follow the `NAME_PARAMS` convention (e.g., `RSI_14`).
- **Pine Parity:** When converting from Pine Script, use `calculate_stdev(ddof=0)` and Wilder-style smoothing (RMA) for ATR.