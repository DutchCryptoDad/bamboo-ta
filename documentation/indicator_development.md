# Bamboo-TA indicator development

Use this guide for new indicators and requested changes. Preserve unrelated
legacy behavior and hand-formatted docstrings. Start with the category,
required inputs and reference calculation. See the [maintainer checklist](../WORKFLOW.md)
for registration, verification and release steps.

## Start from a tested example

The [indicator module](../.agents/skills/bamboo-ta/assets/indicator.py.tmpl)
and [regression tests](../.agents/skills/bamboo-ta/assets/test_indicator.py.tmpl)
implement a trailing midrange with hand-calculated expectations. Both files
are outside indicator discovery. Copy them to the new module and test paths,
then adapt the function, output names, source, parameters, examples and
assertions together. Follow the [baseline workflow](indicator_baselines.md#comparing-additions-across-environments)
before editing and after registration. For a DataFrame use
`finalize_dataframe` and test every output column, including its availability.
See [Ichimoku](../bamboo_ta/trend/ichimoku_cloud.py) for separate projections.

## 1) Scope and Core Rules

1. Place indicator implementations inside `bamboo_ta/` category folders:
   - `candles/`, `momentum/`, `trend/`, `volatility/`, `volume/`, `cycles/`, `utility/`
   Repository-level tests, validators, generated documentation, and contributor
   tooling may be updated at the repository root when the task requires it.
2. Indicators are Series-first APIs (not DataFrame-first), except utility functions that are explicitly DataFrame utilities.
3. Use only necessary imports from:
   - `pandas`, `numpy`, and `bamboo_ta.utils`
4. Always validate inputs with `verify_series()` and normalize offsets with `get_offset()`.
5. Always support `offset` and `fillna`.
6. Resolve fixtures relative to the repository or package location. Do not
   hardcode machine-specific absolute paths. The canonical comparison fixture is
   `bamboo_ta/data/BTC_USDT-1d.json`.

---

## 2) Canonical Implementation Contract

## 2.1 Function signatures

Use type hints and snake_case names.

Preferred patterns:
- Single-series indicator:
  - `def indicator_name(close: pd.Series, length: int = 14, offset: int = 0, fillna: bool | float | str | None = None, prefix: str = "") -> pd.Series:`
- Multi-input indicator:
  - `def indicator_name(high: pd.Series, low: pd.Series, close: pd.Series, ..., offset: int = 0, fillna: bool | float | str | None = None, prefix: str = "") -> pd.Series | pd.DataFrame:`

Notes:
- Include `length` when there is a primary lookback window.
- For multi-window indicators, use meaningful params (`fast`, `slow`, `signal`, etc.).
- `prefix` is recommended for named outputs, especially DataFrame outputs.

### Common options and availability

Register each candle function in its category. The package installs the
keyword-only policy in [the public adapter](../bamboo_ta/_options.py).
Keep the raw calculation causal by default for new indicators. Preserve
warm-up gaps and make output options neutral when omitted. Explicit modes
apply one shift, then fill, then prefix. Test the first candle at which
each output is available. Register an explicit safe path for retrospective
outputs or reject the unsupported setting. Date forecasts at their origin.

Retain existing positional arguments, defaults and distinct period names.
Add a length alias only after verifying that exactly one window is intended.
Keep Ichimoku tenkan and kijun and the independent Stochastic RSI windows.
Review filters and reductions for NON_CANDLE. Run the registry-wide
[policy tests](../tests/test_backtest_options.py), compare baseline hashes
before and after each change and regenerate stubs and reference docs.
See the [migration guide](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-api-consistency/README.md).

## 2.2 Validation pattern (required)

1. Validate each required Series with `verify_series(series, min_period)`.
2. Normalize offset with `offset = get_offset(offset)`.
3. Early return `None` when required validated inputs are `None`.
4. Validate optional inputs only when provided.

## 2.3 Utilities (reuse, do not reimplement)

Prefer helpers from `bamboo_ta/utils.py`:
- `calculate_ema`, `calculate_sma`, `calculate_rma`, `calculate_smma`
- `calculate_atr`, `calculate_stdev(ddof=0 for Pine parity)`
- `crossover`, `crossunder`
- `generate_column_name`
- `resolve_fillna`, `apply_offset_and_fill`, `finalize_dataframe`

Do not duplicate ATR/EMA/SMA/stdev logic in each indicator unless there is a justified, documented behavior difference.

## 2.4 Post-processing (critical)

- For `pd.Series` outputs:
  - Use `fill_value = resolve_fillna(fillna)` then `apply_offset_and_fill(series, offset=offset, fillna=fill_value)`.
- For `pd.DataFrame` outputs:
  - Use `finalize_dataframe(frame, offset=offset, fillna=fillna)`.

Do not call `apply_offset_and_fill` directly on DataFrames.

## 2.5 Output naming

- Include relevant params in names (examples: `RSI_14`, `MACD_12_26_9`).
- For DataFrame outputs, use clear column names (`kc_upper`, `kc_middle`, `kc_lower`, etc.).
- Apply `prefix` consistently when provided.
- Returns section in docstrings must match exact output column names.
- Keep DataFrame outputs minimal and indicator-focused:
  - Include only the final indicator series and essential support series/signals used for interpretation.
  - Do **not** include intermediate/internal calculation columns by default.
  - Add extra debug/intermediate columns only when the user explicitly asks for them.

## 2.6 Calculation style

- Prefer vectorized pandas/numpy operations.
- Use iterative loops only when recurrence depends on previous computed outputs.
- Preserve intentional warm-up NaNs.
- Keep modules analytical: return only indicator calculation series/signals needed for interpretation.
- Do **not** port Pine visualization/UI settings into Python APIs or outputs
  (e.g., colors, plot styles, line widths, glow/ribbon toggles, transparency, barcolor flags, label display switches).

---

## 3) Docstring Contract (required)

Use [frama_channel](../bamboo_ta/trend/frama_channel.py) as a reference for
the depth of the description, key features and interpretation. Inline and
post-assignment docstrings are both supported.

Required sections for each public implementation, in English

1. `Name` and `Description` including the purpose and key features
2. `Sources` with provenance or an explicit analytical definition
3. `Formula` with the actual calculation, smoothing choices and edge cases
4. `Availability` with warm-up, confirmation delay and any future dependence
5. `Interpretation` with the practical meaning of levels or events
6. `Parameters` and `Returns` matching the public signature and output schema
7. `Column meaning + practical usage` covering each result
8. `Examples` and `More info`

Use the public registry as the checklist, including aliases and modules with
multiple exports. Keep Python names in snake_case, annotate parameters and
returns, use descriptive variables, explain non-obvious timing and preserve
the public signature, labels and existing aliases. Format touched indicator
modules with Ruff at 100 columns. Review the rendered help for algorithm,
source, defaults, exact output meanings, first usable bar and confirmation
timing. A leading zero is not proof of signal readiness.

Give every function independent numbered examples for a direct call, a
`df.bta` call and an `IndicatorPipeline` call with a named result retrieved
via `get_result`. Show the required input preparation in the common preamble.
Verify column selection for tables, tuple unpacking and non-tabular results
where applicable. Check completion, both help routes, signatures and aliases.
Run both docstring and example validators, regenerate the README and reference
with `python tools/fetchdocstrings.py`, check generated stubs and run
`python -m pytest -q tests/test_indicator_quality.py tests/test_documentation_generation.py`.
Retain the full test, baseline and exact hash gates. Review explanations
manually as execution alone cannot validate prose.

Docstring rules:
- Parameter list must match real function signature and defaults.
- Returns must state the exact runtime type, Series name, DataFrame columns, and
  tuple components. Document parameter-dependent and prefixed names explicitly.
- Examples must be copy-pasteable and must use variables created in that method
  or in the shared import/setup preamble only.
- Every numbered method must execute successfully by itself. Do not make Method
  2 depend on a result or column created by Method 1.
- Provide at least three genuinely different, applicable methods. Do not inflate
  the count with repeated calls that teach no additional usage pattern.
- For index-aligned DataFrame outputs, the first method must show direct
  multi-column assignment.
- Documentation depth should match `bamboo_ta/trend/ichimoku_cloud.py` style for non-trivial indicators:
  - explain what the indicator does,
  - where the indicator originates from
  - how it adapts/behaves in different market conditions,
  - what each important output means.
  - provide multiple applicable ways to access or store the indicator values.
- Post-assignment docstring style is allowed and should still include all required sections.
- Remove stray/incomplete lines; docstrings must be clean and parseable.
- For index-aligned outputs, include at least one method that adds the values to
  the example DataFrame.
- For a good complex docstring, use
  `bamboo_ta/trend/z_score_predictive_zones.py` and
  `bamboo_ta/trend/ichimoku_cloud.py` as repository-relative references.
- Add clear “column meaning + practical usage” section to the docstring too so that the user understands what the column means.

Multi-column first example pattern:
```python
df[['col1', 'col2', 'col3']] = bta.indicator_name(...)
```

Choose methods by actual return shape and semantics:

- Index-aligned Series: direct assignment, named result/custom column,
  collision-safe `join`, and a verified accessor call and a pipeline.
- Index-aligned DataFrame: direct multi-column assignment, named result with
  individual column access, collision-safe `join`, and a verified accessor call and a pipeline.
- Tuple output: direct tuple unpacking and independent access to each component.
- Filtered/transformed input DataFrame: return and continue with the transformed
  table; do not join its duplicate input columns back to the source.
- Shortened, aggregated, differently indexed, scalar, list, or NumPy output:
  keep it in a separate result variable/table unless alignment is explicitly valid.
- Forward-looking output: keep future rows separate from historical OHLCV and
  demonstrate concatenation only when meaningful for analysis or plotting.

Accessor rules:

- Never infer accessor support merely because the function is exported.
- Execute `df.bta.indicator_name(...)` against the canonical fixture before
  documenting it.
- Pass extra inputs by keyword. Resolve binding gaps before registration and
  compare the raw result across routes at identical settings. Preserve the
  legacy SMA and EMA accessor defaults (20 and 12). Their direct and pipeline
  defaults are both 21. Use an explicit length when comparing them.
- Do not document `append=True` unless that exact call was executed and its
  mutation/return behavior was verified.

Practical-usage rules:

- Boolean signal outputs should demonstrate selecting signal rows.
- Bands/channels should demonstrate alignment with price for comparison/plotting.
- Categorical/state outputs should demonstrate state filtering or counts.
- Cumulative and oscillator outputs should use interpretation appropriate to
  their real baseline/range; do not insert a generic zero-crossing strategy.
- Special operations, such as concatenating Ichimoku historical and future
  spans, belong only to indicators whose outputs support that operation.

Data setup rules:

- Repository validation and reports use `bamboo_ta/data/BTC_USDT-1d.json`.
- Do not reference assumed files such as `BTCUSDT_1d.csv`.
- A self-contained synthetic DataFrame is allowed only when the example requires
  data properties not provided by the canonical fixture.
- Use lowercase `date`, `open`, `high`, `low`, `close`, and `volume` consistently.

Example to follow:

```
bta.ichimoku_cloud.__doc__ =
     """
    Name:
        Ichimoku Kinkō Hyō (Ichimoku Cloud)

    Description:
        Developed Pre WWII as a forecasting model for financial markets.
        It provides a complete picture of support and resistance, target
        buy and sell configurations, and trend directions.

        This implementation matches pandas-ta's Ichimoku calculation, which uses
        (kijun-1) period shifts instead of kijun period shifts. This accounts for
        the difference between traditional 6-day Japanese trading weeks and modern
        5-day trading weeks.

        Returns TWO DataFrames as a tuple:
        1. Historical DataFrame: Current indicator values aligned with input data
        2. Forward-Looking DataFrame: Future cloud spans with extended index

        Key Features:
        - Tenkan-sen (ITS): Short-term trend (Conversion Line)
        - Kijun-sen (IKS): Medium-term trend (Base Line)
        - Senkou Span A (ISA) & Span B (ISB): The Cloud (shifted forward by kijun-1)
        - Chikou Span (ICS): Lagging projection (shifted backward by kijun-1)

    Parameters:
        - high (pd.Series): High prices.
        - low (pd.Series): Low prices.
        - close (pd.Series): Close prices.
        - tenkan (int): Tenkan-sen period. Default is 9.
        - kijun (int): Kijun-sen period. Default is 26.
        - senkou (int): Senkou-span period. Default is 52.
        - include_chikou (bool): Whether to include Chikou Span. Default is True.
        - offset (int): How many periods to offset the result. Default is 0.
        - fillna (bool | float | str | None): Value to fill NaN. Default is None.
        - prefix (str): Prefix for column names. Default is "".

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: A tuple containing:
            1. Historical DataFrame (5 columns when include_chikou=True):
                - ISA_{tenkan}: Senkou Span A (shifted forward)
                - ISB_{kijun}: Senkou Span B (shifted forward)
                - ITS_{tenkan}: Tenkan-sen (Conversion Line)
                - IKS_{kijun}: Kijun-sen (Base Line)
                - ICS_{kijun}: Chikou Span (Lagging Line, if include_chikou=True)

            2. Forward-Looking DataFrame (2 columns, extended index):
                - ISA_{tenkan}: Future Senkou Span A
                - ISB_{kijun}: Future Senkou Span B

    Examples:
        import bamboo_ta as bta
        import pandas as pd

        # Method 1: Direct call - returns tuple of (historical, future)
        ichimoku_df, span_df = bta.ichimoku_cloud(
            high=df['high'],
            low=df['low'],
            close=df['close'],
            tenkan=9,
            kijun=26,
            senkou=52
        )

        # Add CURRENT (historical) indicators to your dataframe
        df = df.join(ichimoku_df)
        # Now df contains: ITS_9, IKS_26, ISA_9, ISB_26, ICS_26

        # Access FUTURE cloud projections (26 periods ahead)
        # span_df has extended index and contains: ISA_9, ISB_26
        print(span_df.head())  # Shows future cloud values

        # Method 2: Extract individual components with custom names
        ichimoku_df, span_df = bta.ichimoku_cloud(df['high'], df['low'], df['close'])

        # Current indicators
        df['tenkan'] = ichimoku_df['ITS_9']
        df['kijun'] = ichimoku_df['IKS_26']
        df['senkou_a'] = ichimoku_df['ISA_9']
        df['senkou_b'] = ichimoku_df['ISB_26']
        df['chikou'] = ichimoku_df['ICS_26']

        # Future cloud projections (separate dataframe)
        future_span_a = span_df['ISA_9']
        future_span_b = span_df['ISB_26']

        # Method 3: Join only the index-aligned historical values
        ichimoku_df, span_df = bta.ichimoku_cloud(
            df['high'], df['low'], df['close'], tenkan=9, kijun=26, senkou=52
        )
        df = df.join(ichimoku_df.add_prefix('ichimoku_'))

        # Method 4: Combine current and future for plotting
        ichimoku_df, span_df = bta.ichimoku_cloud(df['high'], df['low'], df['close'])

        # Concatenate for continuous cloud visualization
        combined_span_a = pd.concat([ichimoku_df['ISA_9'], span_df['ISA_9']])
        combined_span_b = pd.concat([ichimoku_df['ISB_26'], span_df['ISB_26']])

    More info:
        https://www.tradingtechnologies.com/help/x-study/technical-indicator-definitions/ichimoku-ich/
    """
```

---

## 4) Required Test Hook in Indicator Modules

Each new indicator module should include:
1. `test()` function that calls `bamboo_ta.test_indicator`.
2. Main guard:
   - `if __name__ == "__main__": test()`

Recommended compatibility pattern:
```python
from bamboo_ta import test_indicator
test_indicator(globals()['indicator_name'])
```

---

## 5) End-to-End Workflow

1. Define spec:
   - formula, interpretation, source, inputs, output shape.
2. Select category and pattern:
   - use category-appropriate style (momentum/trend/volatility/etc.).
3. Implement:
   - validation -> calculation -> naming -> post-processing.
4. Register:
   - update `bamboo_ta/{category}/__init__.py` import and `__all__`.
5. Verify public access:
   - direct API (`bta.indicator_name`),
   - accessor (`df.bta.indicator_name`) with explicit inputs where necessary,
   - pipeline with alias and raw result retrieval.
6. Add/adjust tests and numerical comparisons.
7. Validate docstring structure and every example method independently.
8. Regenerate `documentation/indicators.md` and the README inventory only after
   the validators pass.
9. Generate the timestamped HTML value report and inspect the last 10 values
   against the TradingView/reference implementation when calculation parity is in scope.

---

## 6) Category Quick Patterns

- Candles: OHLC required; often DataFrame outputs; keep label/boolean columns explicit.
- Momentum: close-driven oscillators; enforce warm-up based on slowest smoothing.
- Trend: moving averages/channels; often multi-line outputs.
- Volatility: usually HLC; prefer `calculate_atr`/`calculate_stdev(ddof=0)`.
- Volume: validate volume rigorously; document cumulative vs absolute semantics.
- Cycles: often sensitive to warm-up and rounding; validate against trusted references.
- Utility: keep pure functions with no side effects.

---

## 7) Agent Invocation Templates

## 7.1 Minimal prompt

```text
Create a Bamboo-TA indicator.

Indicator: [name]
Category: [candles/momentum/trend/volatility/volume/cycles/utility]
Inputs: [close] or [high, low, close] or [close, volume] ...
Output: [Series or DataFrame with exact columns]
Parameters: [defaults]
Formula: [steps]
Source: [URL/paper]

Requirements:
- Follow Bamboo-TA validation, utility, naming, and post-processing contracts.
- Include complete docstring with examples.
- Include test() function and __main__ guard.
- State exact __init__.py export changes needed.
```

---

## 8) Wheel Helper Scripts (Packaging Reference)

If a helper script must be available to end users after `pip install`, follow this pattern:

1. Place the script inside `bamboo_ta/` (not repo root), for example:
   - `bamboo_ta/my_helper.py`
2. Expose a callable `main()` function in each helper script.
3. Register each helper command in `setup.py`.
4. Add entries under `entry_points["console_scripts"]`, for example:

```python
entry_points={
    "console_scripts": [
        "bta-my-helper=bamboo_ta.my_helper:main",
    ],
}
```

Notes:
- If it is not inside `bamboo_ta/` and not registered in `console_scripts`, it will not be installed as a runnable command from the wheel.
- Keep command names stable and prefixed (e.g. `bta-...`) to avoid collisions.
- Package-owned `bta-test-indicators` and `bta-test-all-indicators` commands are
  installed by the wheel. Test scripts in `tools/` are compatibility wrappers.

## 8.1 Pine Script conversion checklist

ATR and True Range variants are inventoried in
`documentation/atr_variants.md`. Preserve the source script's exact smoother,
seed, warm-up, rounding, and missing-value behavior; do not standardize an
indicator merely because another indicator uses a different ATR implementation.

New public functions accepting two or more Series must preserve the exact-index
contract: lengths and indexes, including order and duplicate labels, must match.
Never silently reset, sort, union, align, or reindex these inputs.

When converting from Pine:
1. Match Pine semantics exactly (bar order and indexing).
2. Use exact True Range definition.
3. Use Wilder-style smoothing where Pine does (ATR via RMA behavior).
4. Use `calculate_stdev(..., ddof=0)` for Pine parity.
5. Preserve warm-up behavior and recurrence logic.
6. Return plotted support series/signals when part of indicator interpretation.
7. Exclude visualization-only elements from module params/outputs; convert only analytical calculations and actionable signals.
8. Validate numerically against TradingView/Pine output on shared fixtures.
9. Mirror Pine output intent: exported columns should correspond to the indicator's meaningful final outputs (plots/signals/levels), not every internal computation step.

---

## 9) Testing, Documentation, and Value-Comparison Workflow

Run from repository root:

1. Install editable package:
```bash
pip install -e .
```

2. Indicator harness:
```bash
python tools/test_indicator.py <indicator_name> 1d
bta-test-indicators <indicator_name> 1d
```

3. Module smoke test:
```bash
python -m bamboo_ta.<category>.<indicator_name>
```

4. Docstring contract validation:
```bash
python tools/validate_indicator_docstrings.py
```

5. Execute every complete `Examples:` block and every numbered method independently:
```bash
python tools/validate_indicator_examples.py
```

6. Broader regression:
```bash
python tools/test_all_indicators.py
bta-test-all-indicators 1d
```

7. Regenerate published documentation only after steps 4-6 pass:
```bash
python tools/fetchdocstrings.py
```

8. Generate the TradingView/reference comparison report:
```bash
python tools/export_indicator_values.py
```

This command uses the authoritative public `bamboo_ta.__all__` registry,
loads `bamboo_ta/data/BTC_USDT-1d.json`, executes all documented methods, and
writes `indicator_values_YYYYMMDD_HHMMSS_TZ.html` in the repository root. The
report must contain date/OHLCV context plus the last 10 rows of every returned
column, including separate tuple and future components. It exits nonzero when a
method or module fails, while retaining failure details in the HTML.

9. Final static checks:
```bash
python -m compileall -q bamboo_ta tools/validate_indicator_docstrings.py tools/validate_indicator_examples.py tools/export_indicator_values.py
git diff --check
```

Validation expectations:
- `tools/validate_indicator_docstrings.py`: all discovered functions, zero failures.
- `tools/validate_indicator_examples.py`: all complete blocks and independently
  numbered methods, zero failures.
- `tools/export_indicator_values.py`: every public export accounted for, all
  documented indicator methods executed, zero failures.
- Baseline comparison required (legacy implementation, pandas-ta/TA-Lib, Pine, or analytical reference).
- Use the validation profiles below. Internal calculations retain the absolute `1e-9` limit.
- Capture warm-up NaNs explicitly in assertions.
- Generated HTML is a comparison aid, not proof of numerical parity. A person or
  automated baseline still must compare values with the counterpart implementation.

---

## 10) Documentation Standard for New Indicator Writeups

If additional indicator documentation is requested, use one consolidated notebook instead of many markdown files.

Create:
- `notebooks/test_<indicator_name>.ipynb`


Notebook should include: intro, setup, quick reference, basic usage, interpretation/warm-up, strategy examples, parameter tuning, signal checks, visualization, troubleshooting, manual verification, summary.

NEVER create any other separate files.

---

## 11) Integration and Release Notes

After implementation:
1. Update category exports in `bamboo_ta/{category}/__init__.py`.
2. Compare direct, accessor and pipeline results with identical settings.
3. Update relevant indicator inventories/docs if behavior is new.

Optional build/distribution references:
- `CHANGELOG.md`

---

## 12) Final Delivery Checklist

- [ ] Correct category/file naming
- [ ] Type-hinted function signature
- [ ] `verify_series()` + `get_offset()` validation pattern
- [ ] Utility functions reused (no duplicated core math)
- [ ] Correct post-processing (`Series` vs `DataFrame`)
- [ ] Parameterized, consistent output naming
- [ ] Complete docstring with exact runtime return names and accurate examples
- [ ] Independently executable numbered direct, accessor and pipeline methods
- [ ] Accessor and pipeline examples checked against the direct calculation
- [ ] Output-shape alignment handled correctly (historical/future/filtered/aggregated)
- [ ] `test()` + `__main__` guard included
- [ ] Category `__init__.py` import and `__all__` updated
- [ ] Docstring and example validators report zero failures
- [ ] Harness and broader regression tests run
- [ ] Published documentation regenerated after validation
- [ ] HTML value-comparison report generated when numerical parity is in scope
- [ ] Numerical validation performed or baseline added

---

## 13) Resolved Contradictions (for future edits)

These are settled and should not be reintroduced:

1. `fillna` type is:
   - `bool | float | str | None`
2. DataFrame post-processing uses:
   - `finalize_dataframe(...)`
3. Docstring style requires:
   - all sections listed in the docstring contract above, including output meaning and availability.
4. Module test convention is:
   - `test()` function (not `_test_indicator`) plus `if __name__ == "__main__": test()`
5. Examples require:
   - at least three methods covering direct, accessor and pipeline calls.
6. Accessor documentation requires:
   - runtime verification of binding, defaults and returned data.
7. Future, shortened, aggregated, and filtered outputs:
   - remain separate unless index-safe alignment is explicitly demonstrated.

---

## 14) Lessons Learned (Preserved from Prior Docs)

These points are intentionally retained because they prevent parity bugs and rework.

### 14.1 General indicator creation lessons

- Use the best available reference before coding (official formula/spec, trusted implementation, or Pine source when porting).
- Prefer shared utilities (`calculate_rma`, `calculate_sma`, `calculate_ema`, `calculate_stdev(ddof=0)`) to avoid subtle math drift.
- Name outputs with parameterized conventions and keep output names consistent across code, returns docs, and tests.
- Export indicators immediately in `bamboo_ta/{category}/__init__.py` and `__all__` so harness/accessor coverage works early.
- Smoke-test early with `python tools/test_indicator.py <indicator_name> 1d` before polishing docs.
- Preserve warm-up NaNs intentionally; treat them as part of expected behavior.
- For index-aligned multi-column outputs, keep direct multi-column assignment as
  the first method and list exact returned columns in `Returns`.

### 14.2 Pine/TradingView porting lessons (high impact)

- Respect Pine per-bar execution order exactly; do not reorder stages if recurrence is involved.
- When Pine references previous smoothed values (e.g., `Filt[1]`), use previous smoothed values in Python recurrence too.
- Match Pine indexing/window split semantics exactly (especially half-window logic).
- Preserve Pine warm-up behavior (including early-bar fallbacks like raw `price` usage when applicable).
- Apply identical clamps/bounds from Pine (for example alpha clamps).
- Match signal timing semantics (`crossover`, `crossunder`, bar confirmation behavior).
- Match implementation details that affect parity: MA type, `min_periods`, `adjust`, `ddof`.
- Prefer vectorization, but use iterative loops when stateful recurrence depends on prior computed outputs.
- Add temporary debug dumps for difficult ports (key internal values for last bars) to speed parity diagnosis.
- Validate against TradingView on a fixed fixture with adequate history, the `external` profile and explicit warm-up NaN checks.

### 14.3 ATR/TR and volatility parity reminders

- True Range must be computed exactly as:
  - `max(high-low, abs(high-prev_close), abs(low-prev_close))`
- Pine `ta.atr(length)` behavior is Wilder-style smoothing (`RMA` of true range), not plain SMA.
- Use the repository utility path that reproduces intended behavior, and verify against baseline outputs.

### 14.4 Testing helper lesson

- Keep module-level `test()` as the project standard.
- If additional local debugging helpers are needed during parity work, keep them optional and non-disruptive.

### 14.5 Python/Pandas logic and naming lessons

- For boolean Series, use `shift(1, fill_value=False)` when the initial signal
  should be false. Preserve intentional missing values. Convert object data
  to the intended dtype before filling or applying logical operators.
- **Naming Consistency**: Ensure the filename (e.g., `indicator_name.py`) and the primary function name inside the file match exactly what is exported in the category's `__init__.py`. Typos in filenames or function name mismatches are the most common cause of `ModuleNotFoundError` during testing.

### 14.6 Pandas 3.0 Compatibility and Chained Assignment Prevention

**CRITICAL**: This library must remain compatible with future pandas versions. Pandas 3.0 introduces Copy-on-Write (CoW) as the default behavior, which breaks chained assignment patterns.

**Forbidden patterns** (will cause FutureWarnings and break in pandas 3.0):
```python
# WRONG: Using inplace=True with fillna
result.fillna(value, inplace=True)

# WRONG: Chained assignment
df["col"][row_indexer] = value

# WRONG: Using deprecated fillna with method parameter
result.fillna(method='ffill', inplace=True)
```

**Required patterns** (pandas 3.0 compatible):
```python
# CORRECT: Assign result back to variable
result = result.fillna(value)

# CORRECT: Use modern fillna methods without 'method' parameter
result = result.ffill()  # instead of fillna(method='ffill')
result = result.bfill()  # instead of fillna(method='bfill')

# CORRECT: Use .loc[] for single-step assignment
df.loc[row_indexer, "col"] = values

# CORRECT: Avoid chained indexing by using .loc[] with both indices
series.loc[condition] = value  # not series[condition] = value
```

**Common locations to check**:
1. **Post-processing functions**: Any function that applies offset, fillna, or transformations must use assignment patterns
2. **Utility functions**: `apply_offset_and_fill()` and `finalize_dataframe()` must never use `inplace=True`
3. **Indicator implementations**: Direct `.fillna()`, `.replace()`, or conditional assignment operations
4. **Boolean operations**: When modifying Series based on conditions, always use `.loc[]`

**Testing for compliance**:
```python
# Test indicators don't trigger FutureWarnings
import warnings
warnings.simplefilter('error', FutureWarning)
result = bta.indicator_name(df['close'])
```

**Key principle**:
Every pandas operation that modifies data should return a new object and be assigned back to a variable. Never rely on in-place modifications or chained indexing for assignments.

### 14.7 Detecting Subtle DataFrame Shift Differences and Off-by-One Errors

When comparing implementations against reference libraries (pandas-ta, TA-Lib, TradingView), subtle shift/offset differences are among the most difficult bugs to detect and diagnose. These often manifest as seemingly correct calculations that are simply misaligned by 1-N periods.

**Common symptoms**:
- Values appear correct but don't match reference at the same index
- Manual calculations match your implementation but not the reference
- Pattern shows: `your_value[i] ≈ reference_value[i±1]`

**Case Study: Ichimoku Cloud Shift Discovery**

The Ichimoku Cloud indicator revealed a critical lesson in detecting shift discrepancies:

**Problem**:
- Bamboo-TA Ichimoku values were mathematically correct (manual calculations matched)
- But when compared to pandas-ta, there was a consistent 1-row offset in shifted components (ISA, ISB, ICS)
- Example: `bamboo_isa[i] == pandas_isa[i-1]` for all shifted spans

**Root Cause**:
- Bamboo-TA used `.shift(kijun)` which is `.shift(26)` with default parameters
- Pandas-TA actually uses `.shift(kijun - 1)` which is `.shift(25)`
- This (kijun-1) pattern accounts for the difference between traditional 6-day Japanese trading weeks and modern 5-day weeks

**Diagnostic Methodology** (copy this approach for similar issues):

1. **Create minimal comparison script** with both implementations:
   ```python
   # Compare outputs directly
   pta_result = pta.indicator(...)
   bta_result = bta.indicator(...)

   # Check if values match with offset
   for offset in [-2, -1, 0, 1, 2]:
       if offset < 0:
           matches = (bta_result.iloc[:offset] == pta_result.iloc[-offset:]).sum()
       elif offset > 0:
           matches = (bta_result.iloc[offset:] == pta_result.iloc[:-offset]).sum()
       else:
           matches = (bta_result == pta_result).sum()
       print(f"Offset {offset}: {matches} matches")
   ```

2. **Test offset hypothesis systematically**:
   ```python
   # If you suspect an off-by-one in shifts, test:
   print("Testing if Bamboo[i] = Pandas[i-1]:")
   test_range = slice(100, 140)  # Use reasonable test range

   bamboo_vals = bta_result.iloc[test_range]
   pandas_vals = pta_result.iloc[test_range].shift(1)  # Shift hypothesis

   matches = (bamboo_vals - pandas_vals).abs() < 0.01
   print(f"Matches: {matches.sum()}/{len(matches)}")
   ```

3. **Inspect the reference source code directly**:
   ```python
   # Don't rely on documentation - check actual implementation
   import inspect
   print(inspect.getsource(pta.indicator))

   # Or find the source file
   import pandas_ta
   print(pandas_ta.__file__)  # Then read the actual .py file
   ```

4. **Create side-by-side manual calculations**:
   ```python
   # Calculate the intermediate values manually
   manual_calc = (tenkan + kijun) / 2
   print(f"Manual: {manual_calc[100]}")
   print(f"Bamboo: {bta_result[100]}")
   print(f"Pandas: {pta_result[100]}")

   # Check if manual matches bamboo but not pandas
   # This tells you if your math is right but shifts are wrong
   ```

5. **Focus on shifted components specifically**:
   - Non-shifted values (like Tenkan, Kijun) should match exactly
   - Shifted values (like Senkou Spans, Chikou) are where offsets hide
   - If base calculations match but shifted don't, the issue is in `.shift()` calls

**Prevention checklist**:
- [ ] Always check reference implementation source code, not just documentation
- [ ] Test both shifted and non-shifted outputs separately
- [ ] Document any (period-1) or (period+1) adjustments with clear rationale
- [ ] Add comments explaining historical conventions (like 6-day vs 5-day trading weeks)
- [ ] Create verification scripts that test offset patterns systematically
- [ ] When porting from pandas-ta specifically, check their actual `.shift()` calls

**Red flags that suggest shift issues**:
- "My manual calculations are correct but don't match the reference"
- "The values look right, just offset by 1 bar"
- "Non-shifted components match but shifted ones don't"
- "Reference uses (period-1) but documentation says period"

**Quick diagnostic pattern to add to any indicator comparison**:
```python
def diagnose_shift_offset(bamboo_series, reference_series, name="indicator", test_rows=40):
    """Test if there's a systematic shift offset between implementations."""
    print(f"\n{name} Shift Diagnosis:")
    print(f"Testing last {test_rows} rows\n")

    # Test various offset hypotheses
    for offset in range(-3, 4):
        if offset == 0:
            matches = (bamboo_series.iloc[-test_rows:] - reference_series.iloc[-test_rows:]).abs() < 0.01
        elif offset > 0:
            matches = (bamboo_series.iloc[-test_rows:] - reference_series.iloc[-(test_rows+offset):-offset]).abs() < 0.01
        else:
            matches = (bamboo_series.iloc[-(test_rows-offset):] - reference_series.iloc[-test_rows:]).abs() < 0.01

        match_count = matches.sum() if matches is not None else 0
        status = "✓" if match_count > test_rows * 0.95 else " "
        print(f"{status} Offset {offset:+d}: {match_count}/{test_rows} matches")
```

This methodology saved significant debugging time on Ichimoku Cloud and should be applied whenever indicator values are "correct but misaligned" against a reference implementation.

## Independent indicator validation

Use the [validation framework](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-validation-framework/README.md) before accepting reference changes.
Record independent expected values, input identity, source settings, precision,
excluded history, first valid row, exact event alignment and closed-bar tests.
Select the profile by evidence source before examining results.

- `regression` protects approved outputs and closed-bar checks at absolute
  tolerance `1e-9` and zero relative tolerance. Preserve exact SHA-256 checks.
- `mathematical` checks independent formulas at `1e-9` absolute and zero
  relative tolerance. Run `python tools/validation_pilot.py` for the fixed pilot.
- `external` compares TradingView or third-party numeric references using
  `abs(actual - expected) <= 1e-8 + 1e-10 * abs(expected)`. Record the source,
  profile, precision and scope. Use `--profile external` with the CSV validator.

Require exact timestamps, missing positions, trend directions, crossovers
and trade events under all profiles. List discrete float outputs in `signals`
and sparse chart markers in `presence`. Check decision boundaries separately.
Do not shift signals to obtain agreement. Document confirmation offsets.
For a new indicator, obtain independent evidence before approving the first
baseline. Missing evidence stays pending. For a correction, review the
intentional diff and preserve every unaffected hash. Never use the external
budget to approve regression drift.

Keep raw exports and generated reports local. Treat insufficient precision, missing references
and unconfirmed timing as open findings. Report visual review separately.
The analytical release pilot cannot certify TradingView parity.

## Automated Pine Script validation

Use the [automated Pine project](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/automated-pine-script-validation/README.md)
for registered ports. Review source rights, exact version, hash, input settings
and every plot before executing local code. Run the independent formula,
unchanged archive and diagnostic studies separately. After reviewing the
baseline candidate run `python tools/validate_pine.py --archive "$ARCHIVE"`.
Pass `--hashes "$review/before.json"` for behavior-preserving changes.
Check both engines for timing leaks and disclose every failed or open case.
Do not promote a catalog citation, constant flag or external runtime match
to native TradingView verification. Keep optional engines out of the wheel.

### Precision for new and existing indicators

For a **new indicator** use the four-decimal rule in every initial numeric
reference comparison. Set `"new_indicator": true` on each new CSV case or
pass `new_indicator=True` to the comparison helper with the mathematical
or external profile. The compiler applies this to new pilot mappings.
An otherwise out-of-budget continuous value is acceptable when the signed
values truncated toward zero to four decimal places agree. For example,
3.12345678 and 3.12349876 both give 3.1234. Keep full precision in the
calculation and record the original difference and acceptance reason.
Require at least four documented decimal places. Unknown precision stays open.
Compare timestamps, missing positions, discrete signals and transitions
exactly. Test decision boundaries separately. Never shift events for a match.

For **changes to existing indicators** omit the new-indicator flag. Require
unchanged output hashes for behavior-preserving edits and retain the
regression checks at absolute 1e-9 and relative zero. A new approved baseline
also receives this protection. The four-decimal rule cannot authorize an
existing-output change, baseline replacement or timing exception.

## Native Pine compiler verification

For changes to Pine extraction, state, window rules, warm-up or signals,
follow the [native verification checklist](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/native-tradingview-compiler-verification/README.md).
Run the focused tests and replay local references with the pre-edit hash
snapshot. Review chart identity, first available bar, exact missing rows,
events and the untrimmed comparison. Keep native, PineTS and analytical
evidence separate. Report missing exports and unresolved historical cases.
Repeat the archive comparison after compiler changes. Never approve a
public baseline using compiler agreement alone.

### Interpreting compiler verification

See [compiler verification decisions](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-compiler-verification-framework/README.md#reviewed-outcome).
Investigate every new disagreement. Preserve raw differences even when
diagnostics identify a known external-engine behavior. Distinguish an open
comparison from a compiler failure. Check event positions exactly, including
the first occurrence and unconfirmed history. Compare each new operation
with scalar examples and native exports where available.

For [closure checks](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-compiler-verification-framework/README.md#closure-checks),
keep the flat wave as a negative control. Check its active counterpart
with the same study digest and distinct inputs. Preserve every raw result.
A successful formula coverage check cannot approve external comparisons.
Check the binary64 transport digest before using local PineTS measurements.
Do not infer decimal precision from the digest. Companion windows require
matching timestamps and OHLC across the entire lookback. Never copy a study
marker, volume history, precision or confirmation flag into a partial export.

### Distribution and event history in the local compiler

The five operations below are compiler built-ins. The public Python
indicator registry is unchanged. The fixed-parameter compiler accepts
positional and named arguments, including defaults and v4 unqualified
calls. Window lengths are fixed integers from 1 through 10,000.

| Call | Current calculation contract |
|---|---|
| `ta.variance(source, length, biased=true)` | Population variance by default. False selects sample variance, unavailable at length one. Count valid observations. Use centered differences for near-constant windows. |
| `ta.percentile_nearest_rank(source, length, percentage)` | Select one-based rank ceil(length × percentage / 100), clamped to at least one. |
| `ta.percentile_linear_interpolation(source, length, percentage)` | Interpolate at zero-based position length × percentage / 100 − 0.5, clamped to the endpoints. |
| `ta.valuewhen(condition, source, occurrence)` | Use the current or most recent hit for occurrence zero, the preceding hit for one and so on. Count hits even when their source is missing. |
| `ta.barssince(condition)` | Missing before the first hit, zero on a hit and increasing by one per subsequent bar. |

Percentages are fixed numbers in [0, 100]. Percentile windows with
missing values return NA. Occurrence is a fixed nonnegative integer.
The chart export covers a five-bar population window, 90th percentiles,
a crossover and occurrence zero. Additional scalar tests cover other
settings, including an interior 25th percentile where the methods differ.
Dynamic window sizes and dynamic occurrences are outside this contract.
Run `python -m pytest -q tests/test_pine_distribution.py` and replay
the [native references](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/native-tradingview-compiler-verification/README.md).

## Cumulative validation levels V0 through V5

Follow [indicator validation levels](validation_levels.md) for each new
indicator, Pine port and strategy configuration. Record the attained level
and missing evidence in the review. Use V0 for conversion, V1 for technical
and causal checks, V2 for independent mathematics, V3 for an independent
engine, V4 for reviewed TradingView data and V5 for exact strategy events,
positions and causal replay. V5 denotes a production candidate only.

Require at least V2 for a new indicator using
`python tools/validation_levels.py "$manifest" --require V2`. Combine matching
manifests for higher levels. Do not skip stages, hide failures, reuse stale
evidence or promote incomplete output mappings. Preserve the three
comparison profiles, exact signals, baseline checks and SHA-256 checks.
Review defaults and alternate parameters separately. Existing indicators
do not inherit new ratings from a successful regression run.
