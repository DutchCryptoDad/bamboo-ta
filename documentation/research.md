# Research tools

Use `bamboo_ta.research` for offline analysis. A number, a list of folds and a table
of trades cannot safely be broadcast onto a candle history. These tools therefore
use named batch results. Never use full-sample results as features on earlier candles.
Prices and rates must use consistent units. A return of 0.01 means one percent.

## Quick start

```python
import pandas as pd
import bamboo_ta as bta

df = pd.DataFrame({"returns": [-0.06, 0.03, 0.01, -0.02, 0.04]})
tail = bta.research.expected_shortfall(df.returns, confidence=0.8)
bound = df.bta.research("expected_shortfall", returns=df.returns, confidence=0.8)
outputs = bta.research.run_many({
    "loss": ("expected_shortfall", {"returns": df.returns, "confidence": 0.8}),
    "gain_pain": ("gain_to_pain_ratio", {"returns": df.returns}),
})
assert abs(tail - 0.06) < 1e-12
assert tail == bound == outputs["loss"]
```

For a function whose first input is named `data`, the accessor supplies a copy
of the frame when that argument is omitted. Pass all other inputs explicitly.
The example builder returns fresh synthetic data. Inspect the keyword arguments
and replace them with your own aligned observations. Use `help(function)` to
inspect its contract. Each recipe below runs independently.

## Audit

Replay and provenance checks. Supply deterministic callbacks that preserve the input index.

### candle_confirmation_delay

`candle_confirmation_delay(observed: 'pd.DatetimeIndex', available: 'pd.DatetimeIndex') -> 'pd.Series'`

Signed seconds from event to knowable time. Positive means later confirmation.

Example inputs include `observed`, `available`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("candle_confirmation_delay")
direct = research.candle_confirmation_delay(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("candle_confirmation_delay", **inputs)
batch = research.run_many({"result": ("candle_confirmation_delay", inputs)})
result = batch["result"]
```

### future_perturbation_check

`future_perturbation_check(data: 'pd.DataFrame', calculation: '_Calculation', factor: 'float' = 1.5, atol: 'float' = 0.0) -> 'pd.Series'`

Multiply every possible future numeric suffix by factor and report whether each past is stable.

Use a table of numeric market values. A pass cannot exclude leaks insensitive to scaling.

Example inputs include `data`, `calculation`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("future_perturbation_check")
direct = research.future_perturbation_check(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("future_perturbation_check", **inputs)
batch = research.run_many({"result": ("future_perturbation_check", inputs)})
result = batch["result"]
```

### index_alignment_report

`index_alignment_report(left: 'pd.Index', right: 'pd.Index') -> 'dict[str, int | bool]'`

Report exact sequence equality, unique unmatched labels and extra occurrences on either side.

Example inputs include `left`, `right`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("index_alignment_report")
direct = research.index_alignment_report(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("index_alignment_report", **inputs)
batch = research.run_many({"result": ("index_alignment_report", inputs)})
result = batch["result"]
```

### indicator_cache_key

`indicator_cache_key(name: 'str', parameters: 'dict[str, Any]', data: 'pd.DataFrame', version: 'str') -> 'str'`

Hash implementation version, name, JSON settings, ordered schema, index and pandas value hashes.

Scope to the same runtime and primitive numeric data. Increment version after any formula change.

Example inputs include `name`, `parameters`, `data`, `version`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("indicator_cache_key")
direct = research.indicator_cache_key(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("indicator_cache_key", **inputs)
batch = research.run_many({"result": ("indicator_cache_key", inputs)})
result = batch["result"]
```

### parameter_alias_audit

`parameter_alias_audit(parameters: 'dict[str, Any]', aliases: 'dict[str, str]') -> 'dict[str, Any]'`

Merge a flat alias-to-canonical map. Ignore null alias values and reject conflicting scalars.

Example inputs include `parameters`, `aliases`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("parameter_alias_audit")
direct = research.parameter_alias_audit(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("parameter_alias_audit", **inputs)
batch = research.run_many({"result": ("parameter_alias_audit", inputs)})
result = batch["result"]
```

### pipeline_dependency_check

`pipeline_dependency_check(dependencies: 'dict[str, list[str]]') -> 'list[str]'`

Topologically order named steps after prerequisites. Missing inputs and cycles raise ValueError.

Example inputs include `dependencies`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("pipeline_dependency_check")
direct = research.pipeline_dependency_check(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("pipeline_dependency_check", **inputs)
batch = research.run_many({"result": ("pipeline_dependency_check", inputs)})
result = batch["result"]
```

### prefix_invariance

`prefix_invariance(data: 'pd.DataFrame', calculation: '_Calculation', minimum: 'int' = 1, atol: 'float' = 0.0) -> 'pd.Series'`

At each prefix end check every output so far against full calculation. False indicates drift.

Defaults to exact pandas equality. Use nonzero absolute tolerance only for continuous outputs.

Example inputs include `data`, `calculation`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("prefix_invariance")
direct = research.prefix_invariance(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("prefix_invariance", **inputs)
batch = research.run_many({"result": ("prefix_invariance", inputs)})
result = batch["result"]
```

### same_bar_order_ambiguity

`same_bar_order_ambiguity(high: 'pd.Series', low: 'pd.Series', stop: 'float', target: 'float') -> 'pd.Series'`

Flag bars containing both active levels. OHLC alone cannot establish their first-touch order.

Example inputs include `high`, `low`, `stop`, `target`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("same_bar_order_ambiguity")
direct = research.same_bar_order_ambiguity(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("same_bar_order_ambiguity", **inputs)
batch = research.run_many({"result": ("same_bar_order_ambiguity", inputs)})
result = batch["result"]
```

### signal_availability_audit

`signal_availability_audit(observed: 'pd.DatetimeIndex', available: 'pd.DatetimeIndex') -> 'pd.Series'`

Flag decisions made before the corresponding feature was available, matched by position.

Example inputs include `observed`, `available`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("signal_availability_audit")
direct = research.signal_availability_audit(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("signal_availability_audit", **inputs)
batch = research.run_many({"result": ("signal_availability_audit", inputs)})
result = batch["result"]
```

### signal_replay_diff

`signal_replay_diff(expected: 'pd.Series', actual: 'pd.Series') -> 'pd.DataFrame'`

Return only disagreements at matching timestamps. Missing on both sides counts as equal.

Example inputs include `expected`, `actual`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("signal_replay_diff")
direct = research.signal_replay_diff(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("signal_replay_diff", **inputs)
batch = research.run_many({"result": ("signal_replay_diff", inputs)})
result = batch["result"]
```

### stale_feature_mask

`stale_feature_mask(decision: 'pd.DatetimeIndex', observed: 'pd.DatetimeIndex', max_age: 'str') -> 'pd.Series'`

Flag features older than max_age or dated after their paired decision.

Example inputs include `decision`, `observed`, `max_age`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("stale_feature_mask")
direct = research.stale_feature_mask(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("stale_feature_mask", **inputs)
batch = research.run_many({"result": ("stale_feature_mask", inputs)})
result = batch["result"]
```

### warmup_convergence

`warmup_convergence(data: 'pd.DataFrame', calculation: '_Calculation', atol: 'float' = 1e-09) -> 'pd.Series'`

Test last-row agreement for every trailing history length. Missing final values never pass.

Example inputs include `data`, `calculation`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("warmup_convergence")
direct = research.warmup_convergence(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("warmup_convergence", **inputs)
batch = research.run_many({"result": ("warmup_convergence", inputs)})
result = batch["result"]
```

## Bars

Closed aggregation. Threshold bars never split a source row or emit unfinished tails.

### align_asof_closed

`align_asof_closed(values: 'pd.Series', index: 'pd.DatetimeIndex') -> 'pd.Series'`

Match each decision to its latest available close timestamp. Never backfill from the future.

Example inputs include `values`, `index`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("align_asof_closed")
direct = research.align_asof_closed(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("align_asof_closed", **inputs)
batch = research.run_many({"result": ("align_asof_closed", inputs)})
result = batch["result"]
```

### dollar_bars

`dollar_bars(data: 'pd.DataFrame', threshold: 'float') -> 'pd.DataFrame'`

Close each bar at threshold quote turnover estimated from close times base volume.

Example inputs include `data`, `threshold`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("dollar_bars")
direct = research.dollar_bars(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("dollar_bars", **inputs)
batch = research.run_many({"result": ("dollar_bars", inputs)})
result = batch["result"]
```

### higher_timeframe_availability

`higher_timeframe_availability(index: 'pd.DatetimeIndex', interval: 'str') -> 'pd.DatetimeIndex'`

Map opens to the next UTC bucket close. An open exactly at a boundary starts a new bar.

Example inputs include `index`, `interval`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("higher_timeframe_availability")
direct = research.higher_timeframe_availability(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("higher_timeframe_availability", **inputs)
batch = research.run_many({"result": ("higher_timeframe_availability", inputs)})
result = batch["result"]
```

### range_bars

`range_bars(data: 'pd.DataFrame', threshold: 'float') -> 'pd.DataFrame'`

Group closed observations until the group's maximum high minus minimum low reaches threshold.

Example inputs include `data`, `threshold`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("range_bars")
direct = research.range_bars(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("range_bars", **inputs)
batch = research.run_many({"result": ("range_bars", inputs)})
result = batch["result"]
```

### resample_closed_ohlcv

`resample_closed_ohlcv(data: 'pd.DataFrame', interval: 'str', source_interval: 'str', as_of: 'pd.Timestamp') -> 'pd.DataFrame'`

Aggregate regularly aligned open-labelled candles into complete close-labelled bars.

Use fixed intervals on a UTC epoch grid. Drop incomplete groups including internal gaps.

Example inputs include `data`, `interval`, `source_interval`, `as_of`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("resample_closed_ohlcv")
direct = research.resample_closed_ohlcv(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("resample_closed_ohlcv", **inputs)
batch = research.run_many({"result": ("resample_closed_ohlcv", inputs)})
result = batch["result"]
```

### rolling_time_window

`rolling_time_window(values: 'pd.Series', window: 'str') -> 'pd.DataFrame'`

Count, mean, low and high over irregular clock windows (now - window, now].

Example inputs include `values`, `window`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("rolling_time_window")
direct = research.rolling_time_window(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("rolling_time_window", **inputs)
batch = research.run_many({"result": ("rolling_time_window", inputs)})
result = batch["result"]
```

### session_boundary_flags

`session_boundary_flags(index: 'pd.DatetimeIndex') -> 'pd.Series'`

Mark the first observed bar of each local calendar day, including the first observation.

Example inputs include `index`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("session_boundary_flags")
direct = research.session_boundary_flags(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("session_boundary_flags", **inputs)
batch = research.run_many({"result": ("session_boundary_flags", inputs)})
result = batch["result"]
```

### tick_imbalance_bars

`tick_imbalance_bars(prices: 'pd.Series', sizes: 'pd.Series', threshold: 'int') -> 'pd.DataFrame'`

Close at a fixed absolute signed tick count. Flat ticks inherit prior direction, initially zero.

Example inputs include `prices`, `sizes`, `threshold`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("tick_imbalance_bars")
direct = research.tick_imbalance_bars(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("tick_imbalance_bars", **inputs)
batch = research.run_many({"result": ("tick_imbalance_bars", inputs)})
result = batch["result"]
```

### trading_calendar_mask

`trading_calendar_mask(index: 'pd.DatetimeIndex', sessions: 'pd.DatetimeIndex') -> 'pd.Series'`

True if local date appears in supplied session dates. Intraday holidays require separate filtering.

Example inputs include `index`, `sessions`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("trading_calendar_mask")
direct = research.trading_calendar_mask(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("trading_calendar_mask", **inputs)
batch = research.run_many({"result": ("trading_calendar_mask", inputs)})
result = batch["result"]
```

### volume_bars

`volume_bars(data: 'pd.DataFrame', threshold: 'float') -> 'pd.DataFrame'`

Accumulate closed OHLCV rows until cumulative volume meets threshold. Label at last input.

Example inputs include `data`, `threshold`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("volume_bars")
direct = research.volume_bars(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("volume_bars", **inputs)
batch = research.run_many({"result": ("volume_bars", inputs)})
result = batch["result"]
```

### volume_imbalance_bars

`volume_imbalance_bars(prices: 'pd.Series', sizes: 'pd.Series', threshold: 'float') -> 'pd.DataFrame'`

Close at a fixed absolute net tick-signed volume. Tick direction carries through unchanged prices.

Example inputs include `prices`, `sizes`, `threshold`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("volume_imbalance_bars")
direct = research.volume_imbalance_bars(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("volume_imbalance_bars", **inputs)
batch = research.run_many({"result": ("volume_imbalance_bars", inputs)})
result = batch["result"]
```

## Costs

Transparent one-step cost assumptions for linear orders. Rates use decimal fractions.

### borrow_cost

`borrow_cost(borrowed: 'float', annual_rate: 'float', days: 'float', basis: 'float' = 365.0) -> 'float'`

Simple interest expense on constant borrowed balance under supplied day-count basis.

Example inputs include `borrowed`, `annual_rate`, `days`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("borrow_cost")
direct = research.borrow_cost(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("borrow_cost", **inputs)
batch = research.run_many({"result": ("borrow_cost", inputs)})
result = batch["result"]
```

### break_even_move

`break_even_move(entry_rate: 'float', exit_rate: 'float') -> 'float'`

Fractional long price increase to cover proportional fees at entry and exit.

Example inputs include `entry_rate`, `exit_rate`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("break_even_move")
direct = research.break_even_move(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("break_even_move", **inputs)
batch = research.run_many({"result": ("break_even_move", inputs)})
result = batch["result"]
```

### capacity_estimate

`capacity_estimate(market_volume: 'float', participation: 'float') -> 'float'`

Maximum order quantity under the chosen participation fraction in volume units.

Example inputs include `market_volume`, `participation`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("capacity_estimate")
direct = research.capacity_estimate(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("capacity_estimate", **inputs)
batch = research.run_many({"result": ("capacity_estimate", inputs)})
result = batch["result"]
```

### execution_shortfall

`execution_shortfall(quantity: 'float', arrival: 'float', fill: 'float', fees: 'float' = 0.0) -> 'float'`

Filled-order shortfall in cash versus arrival price. Quantity is negative for sales.

Example inputs include `quantity`, `arrival`, `fill`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("execution_shortfall")
direct = research.execution_shortfall(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("execution_shortfall", **inputs)
batch = research.run_many({"result": ("execution_shortfall", inputs)})
result = batch["result"]
```

### fee_ledger

`fee_ledger(notional: 'pd.Series', rate: 'float') -> 'pd.DataFrame'`

Charge rate on absolute traded amounts. Negative rate represents a rebate.

Example inputs include `notional`, `rate`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("fee_ledger")
direct = research.fee_ledger(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("fee_ledger", **inputs)
batch = research.run_many({"result": ("fee_ledger", inputs)})
result = batch["result"]
```

### fill_ratio

`fill_ratio(requested: 'float', filled: 'float') -> 'float'`

Nonnegative filled amount divided by requested size. Values above one reveal overfills.

Example inputs include `requested`, `filled`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("fill_ratio")
direct = research.fill_ratio(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("fill_ratio", **inputs)
batch = research.run_many({"result": ("fill_ratio", inputs)})
result = batch["result"]
```

### funding_accrual

`funding_accrual(notional: 'pd.Series', rates: 'pd.Series') -> 'pd.Series'`

Cash cost at each funding timestamp. Positive rate means signed longs pay and shorts receive.

Example inputs include `notional`, `rates`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("funding_accrual")
direct = research.funding_accrual(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("funding_accrual", **inputs)
batch = research.run_many({"result": ("funding_accrual", inputs)})
result = batch["result"]
```

### participation_rate

`participation_rate(quantity: 'float', market_volume: 'float') -> 'float'`

Absolute order size divided by reference market volume, in matching units.

Example inputs include `quantity`, `market_volume`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("participation_rate")
direct = research.participation_rate(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("participation_rate", **inputs)
batch = research.run_many({"result": ("participation_rate", inputs)})
result = batch["result"]
```

### queue_wait_time

`queue_wait_time(submitted: 'pd.DatetimeIndex', executed: 'pd.DatetimeIndex') -> 'pd.Series'`

Elapsed seconds to execution for positionally paired filled orders, indexed by submission.

Example inputs include `submitted`, `executed`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("queue_wait_time")
direct = research.queue_wait_time(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("queue_wait_time", **inputs)
batch = research.run_many({"result": ("queue_wait_time", inputs)})
result = batch["result"]
```

### spread_cost

`spread_cost(quantity: 'float', bid: 'float', ask: 'float') -> 'float'`

One-way aggressive fill cost versus mid, ignoring depth.

Example inputs include `quantity`, `bid`, `ask`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("spread_cost")
direct = research.spread_cost(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("spread_cost", **inputs)
batch = research.run_many({"result": ("spread_cost", inputs)})
result = batch["result"]
```

### square_root_impact

`square_root_impact(quantity: 'float', market_volume: 'float', volatility: 'float', coefficient: 'float' = 1.0) -> 'float'`

Model fractional impact magnitude as coefficient times volatility times square-root participation.

Volume and volatility must cover the same horizon. Calibrate coefficient separately.

Example inputs include `quantity`, `market_volume`, `volatility`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("square_root_impact")
direct = research.square_root_impact(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("square_root_impact", **inputs)
batch = research.run_many({"result": ("square_root_impact", inputs)})
result = batch["result"]
```

### turnover_cost

`turnover_cost(weights: 'pd.Series', previous: 'pd.Series', rate: 'float') -> 'float'`

Cost as a NAV fraction using all absolute weight changes, charging both buys and sells.

Example inputs include `weights`, `previous`, `rate`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("turnover_cost")
direct = research.turnover_cost(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("turnover_cost", **inputs)
batch = research.run_many({"result": ("turnover_cost", inputs)})
result = batch["result"]
```

## Drawdowns

Drawdowns on a positive ordered equity curve, including its initial balance.

### average_drawdown_depth

`average_drawdown_depth(equity: 'pd.Series') -> 'float'`

Mean of the deepest relative losses per episode, including open episodes. Zero with none.

Example inputs include `equity`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("average_drawdown_depth")
direct = research.average_drawdown_depth(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("average_drawdown_depth", **inputs)
batch = research.run_many({"result": ("average_drawdown_depth", inputs)})
result = batch["result"]
```

### conditional_drawdown_at_risk

`conditional_drawdown_at_risk(equity: 'pd.Series', confidence: 'float' = 0.95) -> 'float'`

Average largest pointwise relative depths in the worst 1-confidence fraction of bars.

Example inputs include `equity`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("conditional_drawdown_at_risk")
direct = research.conditional_drawdown_at_risk(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("conditional_drawdown_at_risk", **inputs)
batch = research.run_many({"result": ("conditional_drawdown_at_risk", inputs)})
result = batch["result"]
```

### drawdown_area

`drawdown_area(equity: 'pd.Series') -> 'float'`

Sum relative depths using a rectangular area of one unit of time per observation.

Example inputs include `equity`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("drawdown_area")
direct = research.drawdown_area(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("drawdown_area", **inputs)
batch = research.run_many({"result": ("drawdown_area", inputs)})
result = batch["result"]
```

### drawdown_episodes

`drawdown_episodes(equity: 'pd.Series') -> 'pd.DataFrame'`

Summarize each high-water episode by zero-based positions and positive fractional depth.

peak is the last tied high, trough the first deepest point, recovery the first regained
high or NaN. Reports use the entire sample and must not be used at the peak timestamp.

Example inputs include `equity`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("drawdown_episodes")
direct = research.drawdown_episodes(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("drawdown_episodes", **inputs)
batch = research.run_many({"result": ("drawdown_episodes", inputs)})
result = batch["result"]
```

### drawdown_frequency

`drawdown_frequency(equity: 'pd.Series') -> 'float'`

Number of distinct drawdown starts, including an open episode, per equity transition.

Example inputs include `equity`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("drawdown_frequency")
direct = research.drawdown_frequency(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("drawdown_frequency", **inputs)
batch = research.run_many({"result": ("drawdown_frequency", inputs)})
result = batch["result"]
```

### drawup

`drawup(equity: 'pd.Series') -> 'pd.Series'`

Current fractional gain over the running minimum including the current observation.

Example inputs include `equity`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("drawup")
direct = research.drawup(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("drawup", **inputs)
batch = research.run_many({"result": ("drawup", inputs)})
result = batch["result"]
```

### longest_loss_streak

`longest_loss_streak(returns: 'pd.Series') -> 'int'`

Maximum count of consecutive strictly negative returns, reset by zeros or gains.

Example inputs include `returns`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("longest_loss_streak")
direct = research.longest_loss_streak(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("longest_loss_streak", **inputs)
batch = research.run_many({"result": ("longest_loss_streak", inputs)})
result = batch["result"]
```

### pain_index

`pain_index(equity: 'pd.Series') -> 'float'`

Time-average relative depth, including zero at highs and giving each bar equal weight.

Example inputs include `equity`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("pain_index")
direct = research.pain_index(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("pain_index", **inputs)
batch = research.run_many({"result": ("pain_index", inputs)})
result = batch["result"]
```

### recovery_factor

`recovery_factor(equity: 'pd.Series') -> 'float'`

Net monetary change divided by maximum monetary drawdown, NaN without losses.

Example inputs include `equity`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("recovery_factor")
direct = research.recovery_factor(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("recovery_factor", **inputs)
batch = research.run_many({"result": ("recovery_factor", inputs)})
result = batch["result"]
```

### rolling_max_drawdown

`rolling_max_drawdown(equity: 'pd.Series', length: 'int' = 20) -> 'pd.Series'`

Maximum positive peak-to-later-trough decline entirely inside each full trailing window.

Example inputs include `equity`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("rolling_max_drawdown")
direct = research.rolling_max_drawdown(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("rolling_max_drawdown", **inputs)
batch = research.run_many({"result": ("rolling_max_drawdown", inputs)})
result = batch["result"]
```

### time_to_recovery

`time_to_recovery(equity: 'pd.Series') -> 'pd.Series'`

Retrospective bars from each episode trough to recovery. Unfinished episodes return NaN.

Example inputs include `equity`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("time_to_recovery")
direct = research.time_to_recovery(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("time_to_recovery", **inputs)
batch = research.run_many({"result": ("time_to_recovery", inputs)})
result = batch["result"]
```

### underwater_duration

`underwater_duration(equity: 'pd.Series') -> 'pd.Series'`

Count consecutive bars strictly below the running high. A tied high resets to zero.

Example inputs include `equity`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("underwater_duration")
direct = research.underwater_duration(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("underwater_duration", **inputs)
batch = research.run_many({"result": ("underwater_duration", inputs)})
result = batch["result"]
```

## Portfolio

Portfolio algebra with explicit asset order. Use contemporaneously available holdings only.

### diversification_ratio

`diversification_ratio(weights: 'pd.Series', covariance: 'pd.DataFrame') -> 'float'`

Long-only weighted asset volatilities divided by portfolio volatility.

Example inputs include `covariance`, `weights`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("diversification_ratio")
direct = research.diversification_ratio(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("diversification_ratio", **inputs)
batch = research.run_many({"result": ("diversification_ratio", inputs)})
result = batch["result"]
```

### drifted_weights

`drifted_weights(weights: 'pd.Series', returns: 'pd.Series') -> 'pd.Series'`

End-of-period weights after fractional asset returns with any unallocated cash earning zero.

Example inputs include `weights`, `returns`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("drifted_weights")
direct = research.drifted_weights(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("drifted_weights", **inputs)
batch = research.run_many({"result": ("drifted_weights", inputs)})
result = batch["result"]
```

### effective_number_of_bets

`effective_number_of_bets(weights: 'pd.Series') -> 'float'`

Inverse concentration of gross weight shares. Counts positions, not independent risk factors.

Example inputs include `weights`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("effective_number_of_bets")
direct = research.effective_number_of_bets(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("effective_number_of_bets", **inputs)
batch = research.run_many({"result": ("effective_number_of_bets", inputs)})
result = batch["result"]
```

### equal_risk_weights

`equal_risk_weights(covariance: 'pd.DataFrame', tolerance: 'float' = 1e-10, max_iter: 'int' = 1000) -> 'pd.Series'`

Long-only equal risk budgets by cyclic coordinate descent, normalized to sum to one.

Solve w[i] times (covariance @ w)[i] = 1 before normalization. Raise on nonconvergence.

Example inputs include `covariance`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("equal_risk_weights")
direct = research.equal_risk_weights(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("equal_risk_weights", **inputs)
batch = research.run_many({"result": ("equal_risk_weights", inputs)})
result = batch["result"]
```

### inverse_volatility_weights

`inverse_volatility_weights(covariance: 'pd.DataFrame') -> 'pd.Series'`

Long-only weights proportional to reciprocal asset volatility, ignoring correlations.

Example inputs include `covariance`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("inverse_volatility_weights")
direct = research.inverse_volatility_weights(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("inverse_volatility_weights", **inputs)
batch = research.run_many({"result": ("inverse_volatility_weights", inputs)})
result = batch["result"]
```

### marginal_risk_contribution

`marginal_risk_contribution(weights: 'pd.Series', covariance: 'pd.DataFrame') -> 'pd.Series'`

Volatility gradient, covariance times weights divided by portfolio standard deviation.

Multiply by signed weights to obtain additive component contributions.

Example inputs include `covariance`, `weights`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("marginal_risk_contribution")
direct = research.marginal_risk_contribution(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("marginal_risk_contribution", **inputs)
batch = research.run_many({"result": ("marginal_risk_contribution", inputs)})
result = batch["result"]
```

### minimum_variance_weights

`minimum_variance_weights(covariance: 'pd.DataFrame') -> 'pd.Series'`

Fully invested global minimum variance solution. Short positions are permitted.

Example inputs include `covariance`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("minimum_variance_weights")
direct = research.minimum_variance_weights(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("minimum_variance_weights", **inputs)
batch = research.run_many({"result": ("minimum_variance_weights", inputs)})
result = batch["result"]
```

### portfolio_factor_exposure

`portfolio_factor_exposure(weights: 'pd.Series', loadings: 'pd.DataFrame') -> 'pd.Series'`

Weight each asset's factor loadings and sum by factor. Rows are assets, columns are factors.

Example inputs include `weights`, `loadings`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("portfolio_factor_exposure")
direct = research.portfolio_factor_exposure(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("portfolio_factor_exposure", **inputs)
batch = research.run_many({"result": ("portfolio_factor_exposure", inputs)})
result = batch["result"]
```

### portfolio_turnover

`portfolio_turnover(weights: 'pd.Series', previous: 'pd.Series') -> 'float'`

Half L1 weight change for fully invested portfolios. Include cash as an asset when applicable.

Example inputs include `weights`, `previous`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("portfolio_turnover")
direct = research.portfolio_turnover(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("portfolio_turnover", **inputs)
batch = research.run_many({"result": ("portfolio_turnover", inputs)})
result = batch["result"]
```

### rolling_covariance

`rolling_covariance(data: 'pd.DataFrame', length: 'int' = 20) -> 'pd.DataFrame'`

Trailing sample covariance of simultaneous asset returns, indexed by time then asset.

First length-1 matrices are missing. Data columns are ordered asset identifiers.

Example inputs include `data`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("rolling_covariance")
direct = research.rolling_covariance(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("rolling_covariance", **inputs)
batch = research.run_many({"result": ("rolling_covariance", inputs)})
result = batch["result"]
```

### shrinkage_covariance

`shrinkage_covariance(data: 'pd.DataFrame', intensity: 'float' = 0.2) -> 'pd.DataFrame'`

Blend sample covariance toward its diagonal by a fixed fraction. Variances stay unchanged.

Example inputs include `data`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("shrinkage_covariance")
direct = research.shrinkage_covariance(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("shrinkage_covariance", **inputs)
batch = research.run_many({"result": ("shrinkage_covariance", inputs)})
result = batch["result"]
```

### stress_scenario_pnl

`stress_scenario_pnl(weights: 'pd.Series', scenarios: 'pd.DataFrame', equity: 'float') -> 'pd.Series'`

Linear cash P&L by scenario row given fractional asset shocks in each column.

Example inputs include `weights`, `scenarios`, `equity`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("stress_scenario_pnl")
direct = research.stress_scenario_pnl(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("stress_scenario_pnl", **inputs)
batch = research.run_many({"result": ("stress_scenario_pnl", inputs)})
result = batch["result"]
```

## Quality

OHLCV checks. Datetime indexes label bar opens unless specified.

### bar_completion_ratio

`bar_completion_ratio(index: 'pd.DatetimeIndex', interval: 'str', as_of: 'pd.Timestamp') -> 'pd.Series'`

Elapsed share of each fixed interval since bar open, clipped to zero through one.

Example inputs include `index`, `interval`, `as_of`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("bar_completion_ratio")
direct = research.bar_completion_ratio(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("bar_completion_ratio", **inputs)
batch = research.run_many({"result": ("bar_completion_ratio", inputs)})
result = batch["result"]
```

### candle_revision_diff

`candle_revision_diff(original: 'pd.DataFrame', revised: 'pd.DataFrame') -> 'pd.DataFrame'`

Boolean OHLCV differences on the union of timestamps. Missing or added rows flag all fields.

Example inputs include `original`, `revised`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("candle_revision_diff")
direct = research.candle_revision_diff(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("candle_revision_diff", **inputs)
batch = research.run_many({"result": ("candle_revision_diff", inputs)})
result = batch["result"]
```

### data_freshness

`data_freshness(index: 'pd.DatetimeIndex', as_of: 'pd.Timestamp') -> 'float'`

Age in seconds of the most recent timestamp at or before as_of, NaN if absent.

Example inputs include `index`, `as_of`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("data_freshness")
direct = research.data_freshness(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("data_freshness", **inputs)
batch = research.run_many({"result": ("data_freshness", inputs)})
result = batch["result"]
```

### duplicate_bar_conflicts

`duplicate_bar_conflicts(data: 'pd.DataFrame') -> 'pd.Series'`

Flag every row sharing an index label with a different OHLCV record, counting missingness.

Example inputs include `data`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("duplicate_bar_conflicts")
direct = research.duplicate_bar_conflicts(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("duplicate_bar_conflicts", **inputs)
batch = research.run_many({"result": ("duplicate_bar_conflicts", inputs)})
result = batch["result"]
```

### extreme_return_flags

`extreme_return_flags(values: 'pd.Series', length: 'int' = 20, threshold: 'float' = 4.0) -> 'pd.Series'`

Compare current simple return with preceding full window mean and sample deviation.

Leading unready rows are false. Any departure from a constant history is flagged.

Example inputs include `values`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("extreme_return_flags")
direct = research.extreme_return_flags(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("extreme_return_flags", **inputs)
batch = research.run_many({"result": ("extreme_return_flags", inputs)})
result = batch["result"]
```

### incomplete_candle_mask

`incomplete_candle_mask(index: 'pd.DatetimeIndex', interval: 'str', as_of: 'pd.Timestamp') -> 'pd.Series'`

True for opens whose fixed-duration bar has not closed by as_of, including future bars.

Example inputs include `index`, `interval`, `as_of`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("incomplete_candle_mask")
direct = research.incomplete_candle_mask(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("incomplete_candle_mask", **inputs)
batch = research.run_many({"result": ("incomplete_candle_mask", inputs)})
result = batch["result"]
```

### missing_candle_intervals

`missing_candle_intervals(index: 'pd.DatetimeIndex', interval: 'str') -> 'pd.DatetimeIndex'`

Expected opens absent between first and last open on a fixed grid. Off-grid rows raise.

Example inputs include `index`, `interval`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("missing_candle_intervals")
direct = research.missing_candle_intervals(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("missing_candle_intervals", **inputs)
batch = research.run_many({"result": ("missing_candle_intervals", inputs)})
result = batch["result"]
```

### ohlcv_integrity

`ohlcv_integrity(data: 'pd.DataFrame') -> 'pd.DataFrame'`

Return row flags for missing/non-finite fields, invalid high-low envelopes and negative volume.

True denotes a defect. Malformed strings count as missing values.

Example inputs include `data`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("ohlcv_integrity")
direct = research.ohlcv_integrity(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("ohlcv_integrity", **inputs)
batch = research.run_many({"result": ("ohlcv_integrity", inputs)})
result = batch["result"]
```

### price_tick_violations

`price_tick_violations(values: 'pd.Series', tick_size: 'float', tolerance: 'float' = 1e-08) -> 'pd.Series'`

Flag prices farther than tolerance ticks from their nearest legal tick multiple.

Example inputs include `values`, `tick_size`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("price_tick_violations")
direct = research.price_tick_violations(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("price_tick_violations", **inputs)
batch = research.run_many({"result": ("price_tick_violations", inputs)})
result = batch["result"]
```

### session_coverage

`session_coverage(index: 'pd.DatetimeIndex', interval: 'str') -> 'pd.Series'`

Fraction of expected fixed-grid opens present for each local calendar day, including gaps.

Requires a whole number of intervals per local day. First and last days are also scored in full.

Example inputs include `index`, `interval`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("session_coverage")
direct = research.session_coverage(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("session_coverage", **inputs)
batch = research.run_many({"result": ("session_coverage", inputs)})
result = batch["result"]
```

### stale_price_runs

`stale_price_runs(values: 'pd.Series', minimum: 'int' = 3) -> 'pd.Series'`

Flag rows from the minimum-th consecutive identical observed price, never earlier rows.

Example inputs include `values`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("stale_price_runs")
direct = research.stale_price_runs(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("stale_price_runs", **inputs)
batch = research.run_many({"result": ("stale_price_runs", inputs)})
result = batch["result"]
```

### timestamp_jitter

`timestamp_jitter(index: 'pd.DatetimeIndex', interval: 'str') -> 'pd.Series'`

Signed actual minus expected interval in seconds. First observation has no prior interval.

Example inputs include `index`, `interval`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("timestamp_jitter")
direct = research.timestamp_jitter(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("timestamp_jitter", **inputs)
batch = research.run_many({"result": ("timestamp_jitter", inputs)})
result = batch["result"]
```

### volume_unit_check

`volume_unit_check(base_volume: 'pd.Series', quote_volume: 'pd.Series', price: 'pd.Series', tolerance: 'float' = 0.05) -> 'pd.Series'`

Flag quote amount outside relative tolerance of base volume times reference price.

Use a volume-weighted reference for exact checks. A closing price is only an approximation.

Example inputs include `base_volume`, `quote_volume`, `price`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("volume_unit_check")
direct = research.volume_unit_check(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("volume_unit_check", **inputs)
batch = research.run_many({"result": ("volume_unit_check", inputs)})
result = batch["result"]
```

## Risk

Full-sample risk measures on simple, fractional period returns.

A positive VaR is a loss. Ratios with zero denominators are undefined (NaN).
All observations must be finite. These retrospective tools are not entry signals.

### calmar_ratio

`calmar_ratio(returns: 'pd.Series', periods: 'int' = 252) -> 'float'`

CAGR divided by maximum relative drawdown including initial equity of one.

Set periods to observations per year, e.g. 365 for daily crypto data.

Example inputs include `returns`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("calmar_ratio")
direct = research.calmar_ratio(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("calmar_ratio", **inputs)
batch = research.run_many({"result": ("calmar_ratio", inputs)})
result = batch["result"]
```

### cornish_fisher_var

`cornish_fisher_var(returns: 'pd.Series', confidence: 'float' = 0.95) -> 'float'`

Cornish–Fisher loss quantile with unbiased skew, excess kurtosis and squared skew correction.

Requires four returns. The approximation can be non-monotone in heavy tails.

Example inputs include `returns`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("cornish_fisher_var")
direct = research.cornish_fisher_var(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("cornish_fisher_var", **inputs)
batch = research.run_many({"result": ("cornish_fisher_var", inputs)})
result = batch["result"]
```

### expected_shortfall

`expected_shortfall(returns: 'pd.Series', confidence: 'float' = 0.95) -> 'float'`

Average losses in the worst (1-confidence) mass with fractional boundary weight.

Example inputs include `returns`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("expected_shortfall")
direct = research.expected_shortfall(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("expected_shortfall", **inputs)
batch = research.run_many({"result": ("expected_shortfall", inputs)})
result = batch["result"]
```

### gain_to_pain_ratio

`gain_to_pain_ratio(returns: 'pd.Series') -> 'float'`

Net arithmetic return sum divided by absolute gross loss, using the supplied frequency.

Example inputs include `returns`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("gain_to_pain_ratio")
direct = research.gain_to_pain_ratio(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("gain_to_pain_ratio", **inputs)
batch = research.run_many({"result": ("gain_to_pain_ratio", inputs)})
result = batch["result"]
```

### historical_var

`historical_var(returns: 'pd.Series', confidence: 'float' = 0.95) -> 'float'`

Return the linear empirical confidence quantile of losses, minus simple returns.

Example inputs include `returns`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("historical_var")
direct = research.historical_var(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("historical_var", **inputs)
batch = research.run_many({"result": ("historical_var", inputs)})
result = batch["result"]
```

### kappa_three

`kappa_three(returns: 'pd.Series', target: 'float' = 0.0) -> 'float'`

Mean excess over per-period target divided by the cube root of third lower partial moment.

Example inputs include `returns`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("kappa_three")
direct = research.kappa_three(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("kappa_three", **inputs)
batch = research.run_many({"result": ("kappa_three", inputs)})
result = batch["result"]
```

### lower_partial_moment

`lower_partial_moment(returns: 'pd.Series', target: 'float' = 0.0, order: 'int' = 2) -> 'float'`

Mean positive target shortfall raised to order, including zeros for all other periods.

Example inputs include `returns`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("lower_partial_moment")
direct = research.lower_partial_moment(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("lower_partial_moment", **inputs)
batch = research.run_many({"result": ("lower_partial_moment", inputs)})
result = batch["result"]
```

### martin_ratio

`martin_ratio(returns: 'pd.Series', periods: 'int' = 252, annual_target: 'float' = 0.0) -> 'float'`

Annualized geometric excess over annual_target per unit RMS drawdown (Ulcer Index).

periods denotes observations per year. Both excess and drawdowns use fractional units.

Example inputs include `returns`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("martin_ratio")
direct = research.martin_ratio(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("martin_ratio", **inputs)
batch = research.run_many({"result": ("martin_ratio", inputs)})
result = batch["result"]
```

### omega_ratio

`omega_ratio(returns: 'pd.Series', target: 'float' = 0.0) -> 'float'`

Sum excess above the per-period target divided by summed shortfall below it.

Example inputs include `returns`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("omega_ratio")
direct = research.omega_ratio(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("omega_ratio", **inputs)
batch = research.run_many({"result": ("omega_ratio", inputs)})
result = batch["result"]
```

### pain_ratio

`pain_ratio(returns: 'pd.Series', periods: 'int' = 252, annual_target: 'float' = 0.0) -> 'float'`

CAGR minus annual target per unit mean drawdown. periods is observations per year.

Example inputs include `returns`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("pain_ratio")
direct = research.pain_ratio(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("pain_ratio", **inputs)
batch = research.run_many({"result": ("pain_ratio", inputs)})
result = batch["result"]
```

### parametric_var

`parametric_var(returns: 'pd.Series', confidence: 'float' = 0.95) -> 'float'`

Estimate one-period Gaussian loss quantile using sample standard deviation.

Example inputs include `returns`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("parametric_var")
direct = research.parametric_var(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("parametric_var", **inputs)
batch = research.run_many({"result": ("parametric_var", inputs)})
result = batch["result"]
```

### tail_ratio

`tail_ratio(returns: 'pd.Series', confidence: 'float' = 0.95) -> 'float'`

Absolute upper divided by absolute lower symmetric empirical quantile. Use confidence > 0.5.

Example inputs include `returns`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("tail_ratio")
direct = research.tail_ratio(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("tail_ratio", **inputs)
batch = research.run_many({"result": ("tail_ratio", inputs)})
result = batch["result"]
```

## Signals

Causal signal transformations. Binary inputs are observed events, including level repeats.

### alternating_events

`alternating_events(signals: 'pd.Series') -> 'pd.Series'`

Keep the first nonzero direction and subsequent reversals. Zero means no event.

Example inputs include `signals`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("alternating_events")
direct = research.alternating_events(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("alternating_events", **inputs)
batch = research.run_many({"result": ("alternating_events", inputs)})
result = batch["result"]
```

### bars_since_event

`bars_since_event(condition: 'pd.Series') -> 'pd.Series'`

Zero on true bars, elapsed rows since last true otherwise. NaN before first event.

Example inputs include `condition`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("bars_since_event")
direct = research.bars_since_event(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("bars_since_event", **inputs)
batch = research.run_many({"result": ("bars_since_event", inputs)})
result = batch["result"]
```

### event_confluence

`event_confluence(data: 'pd.DataFrame', minimum: 'int' = 2) -> 'pd.Series'`

Require minimum simultaneous true votes across distinct binary columns.

Example inputs include `data`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("event_confluence")
direct = research.event_confluence(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("event_confluence", **inputs)
batch = research.run_many({"result": ("event_confluence", inputs)})
result = batch["result"]
```

### event_debounce

`event_debounce(condition: 'pd.Series', quiet_bars: 'int' = 1) -> 'pd.Series'`

Accept an event only after quiet_bars rows without raw events. Accept the first event.

Example inputs include `condition`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("event_debounce")
direct = research.event_debounce(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("event_debounce", **inputs)
batch = research.run_many({"result": ("event_debounce", inputs)})
result = batch["result"]
```

### hysteresis_state

`hysteresis_state(values: 'pd.Series', low: 'float', high: 'float', initial: 'bool' = False) -> 'pd.Series'`

Latch on at or above high, off at or below low, and retain prior state between thresholds.

Example inputs include `values`, `low`, `high`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("hysteresis_state")
direct = research.hysteresis_state(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("hysteresis_state", **inputs)
batch = research.run_many({"result": ("hysteresis_state", inputs)})
result = batch["result"]
```

### resolve_signal_conflicts

`resolve_signal_conflicts(buy: 'pd.Series', sell: 'pd.Series', tie: 'int' = 0) -> 'pd.Series'`

Encode buy as +1, sell as -1, no event as zero. Simultaneous events use tie (-1,0,+1).

Example inputs include `buy`, `sell`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("resolve_signal_conflicts")
direct = research.resolve_signal_conflicts(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("resolve_signal_conflicts", **inputs)
batch = research.run_many({"result": ("resolve_signal_conflicts", inputs)})
result = batch["result"]
```

### sequence_within_bars

`sequence_within_bars(first: 'pd.Series', second: 'pd.Series', bars: 'int' = 3) -> 'pd.Series'`

Flag second when a first occurred strictly earlier among the preceding bars rows.

Example inputs include `first`, `second`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("sequence_within_bars")
direct = research.sequence_within_bars(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("sequence_within_bars", **inputs)
batch = research.run_many({"result": ("sequence_within_bars", inputs)})
result = batch["result"]
```

### signal_cooldown

`signal_cooldown(condition: 'pd.Series', bars: 'int' = 1) -> 'pd.Series'`

Suppress the next bars rows after each accepted event. Ignored hits do not restart the timer.

Example inputs include `condition`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("signal_cooldown")
direct = research.signal_cooldown(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("signal_cooldown", **inputs)
batch = research.run_many({"result": ("signal_cooldown", inputs)})
result = batch["result"]
```

### signal_expiry

`signal_expiry(condition: 'pd.Series', lifetime: 'int' = 3) -> 'pd.Series'`

Keep events active for lifetime bars including the trigger. Repeated hits refresh expiry.

Example inputs include `condition`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("signal_expiry")
direct = research.signal_expiry(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("signal_expiry", **inputs)
batch = research.run_many({"result": ("signal_expiry", inputs)})
result = batch["result"]
```

### signal_persistence

`signal_persistence(condition: 'pd.Series', bars: 'int' = 2) -> 'pd.Series'`

True after at least bars consecutive true observations, including the current row.

Example inputs include `condition`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("signal_persistence")
direct = research.signal_persistence(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("signal_persistence", **inputs)
batch = research.run_many({"result": ("signal_persistence", inputs)})
result = batch["result"]
```

### signal_to_position

`signal_to_position(signals: 'pd.Series', exit_event: 'pd.Series', delay: 'int' = 1) -> 'pd.Series'`

Latch signed entries until exit or reversal, then delay execution. Exit wins a tie.

Example inputs include `signals`, `exit_event`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("signal_to_position")
direct = research.signal_to_position(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("signal_to_position", **inputs)
batch = research.run_many({"result": ("signal_to_position", inputs)})
result = batch["result"]
```

### value_when_event

`value_when_event(condition: 'pd.Series', values: 'pd.Series', occurrence: 'int' = 0) -> 'pd.Series'`

Value at occurrence-th most recent true bar (zero means latest). Missing values stay missing.

Example inputs include `condition`, `values`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("value_when_event")
direct = research.value_when_event(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("value_when_event", **inputs)
batch = research.run_many({"result": ("value_when_event", inputs)})
result = batch["result"]
```

## Sizing

One-step sizing arithmetic for linear instruments, excluding fees unless supplied.

### atr_risk_size

`atr_risk_size(equity: 'float', risk_fraction: 'float', atr: 'float', multiple: 'float' = 2.0, multiplier: 'float' = 1.0) -> 'float'`

Divide loss budget by a stop distance of multiple ATRs times contract multiplier.

Example inputs include `equity`, `risk_fraction`, `atr`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("atr_risk_size")
direct = research.atr_risk_size(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("atr_risk_size", **inputs)
batch = research.run_many({"result": ("atr_risk_size", inputs)})
result = batch["result"]
```

### contract_notional

`contract_notional(quantity: 'float', price: 'float', multiplier: 'float' = 1.0) -> 'float'`

Signed linear contract notional in quote units at price.

Example inputs include `quantity`, `price`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("contract_notional")
direct = research.contract_notional(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("contract_notional", **inputs)
batch = research.run_many({"result": ("contract_notional", inputs)})
result = batch["result"]
```

### fixed_fractional_size

`fixed_fractional_size(equity: 'float', risk_fraction: 'float', entry: 'float', stop: 'float', multiplier: 'float' = 1.0) -> 'float'`

Unsigned contracts risking equity times risk_fraction at stop. Excludes gaps and slippage.

Example inputs include `equity`, `risk_fraction`, `entry`, `stop`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("fixed_fractional_size")
direct = research.fixed_fractional_size(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("fixed_fractional_size", **inputs)
batch = research.run_many({"result": ("fixed_fractional_size", inputs)})
result = batch["result"]
```

### fractional_kelly_size

`fractional_kelly_size(win_probability: 'float', payoff: 'float', fraction: 'float' = 0.5) -> 'float'`

Nonnegative fraction of bankroll at risk under fixed binary net win-to-loss odds.

Example inputs include `win_probability`, `payoff`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("fractional_kelly_size")
direct = research.fractional_kelly_size(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("fractional_kelly_size", **inputs)
batch = research.run_many({"result": ("fractional_kelly_size", inputs)})
result = batch["result"]
```

### leverage_cap

`leverage_cap(notional: 'float', equity: 'float', max_leverage: 'float' = 1.0) -> 'float'`

Clip signed requested notional to plus or minus equity times maximum leverage.

Example inputs include `notional`, `equity`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("leverage_cap")
direct = research.leverage_cap(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("leverage_cap", **inputs)
batch = research.run_many({"result": ("leverage_cap", inputs)})
result = batch["result"]
```

### liquidation_distance

`liquidation_distance(mark: 'float', liquidation_price: 'float', side: 'int' = 1) -> 'float'`

Fractional adverse move to supplied liquidation level, negative if breached. Long +1, short -1.

Example inputs include `mark`, `liquidation_price`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("liquidation_distance")
direct = research.liquidation_distance(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("liquidation_distance", **inputs)
batch = research.run_many({"result": ("liquidation_distance", inputs)})
result = batch["result"]
```

### margin_utilization

`margin_utilization(used_margin: 'float', equity: 'float') -> 'float'`

Used margin divided by positive equity, possibly above one.

Example inputs include `used_margin`, `equity`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("margin_utilization")
direct = research.margin_utilization(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("margin_utilization", **inputs)
batch = research.run_many({"result": ("margin_utilization", inputs)})
result = batch["result"]
```

### portfolio_heat

`portfolio_heat(quantities: 'pd.Series', entries: 'pd.Series', stops: 'pd.Series', equity: 'float') -> 'float'`

Gross absolute entry-to-stop exposure divided by equity, one row per linear position.

Example inputs include `quantities`, `entries`, `stops`, `equity`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("portfolio_heat")
direct = research.portfolio_heat(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("portfolio_heat", **inputs)
batch = research.run_many({"result": ("portfolio_heat", inputs)})
result = batch["result"]
```

### position_rounding

`position_rounding(quantity: 'float', step: 'float', minimum: 'float' = 0.0) -> 'float'`

Round signed quantity toward zero on a decimal lot grid. Return zero below minimum.

Example inputs include `quantity`, `step`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("position_rounding")
direct = research.position_rounding(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("position_rounding", **inputs)
batch = research.run_many({"result": ("position_rounding", inputs)})
result = batch["result"]
```

### risk_of_ruin_estimate

`risk_of_ruin_estimate(win_probability: 'float', capital_units: 'int') -> 'float'`

Infinite-horizon gambler's ruin probability for independent equal-size +1 or -1 bets.

Example inputs include `win_probability`, `capital_units`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("risk_of_ruin_estimate")
direct = research.risk_of_ruin_estimate(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("risk_of_ruin_estimate", **inputs)
batch = research.run_many({"result": ("risk_of_ruin_estimate", inputs)})
result = batch["result"]
```

### tick_value

`tick_value(tick_size: 'float', multiplier: 'float' = 1.0, conversion_rate: 'float' = 1.0) -> 'float'`

Cash per tick per linear contract at the supplied quote-to-account conversion rate.

Example inputs include `tick_size`, `multiplier`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("tick_value")
direct = research.tick_value(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("tick_value", **inputs)
batch = research.run_many({"result": ("tick_value", inputs)})
result = batch["result"]
```

### volatility_target_size

`volatility_target_size(equity: 'float', price: 'float', realized_vol: 'float', target_vol: 'float', max_leverage: 'float' = 1.0) -> 'float'`

Units at capped target-to-realized volatility leverage, with both volatilities on one horizon.

Example inputs include `equity`, `price`, `realized_vol`, `target_vol`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("volatility_target_size")
direct = research.volatility_target_size(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("volatility_target_size", **inputs)
batch = research.run_many({"result": ("volatility_target_size", inputs)})
result = batch["result"]
```

## Trades

Retrospective trade outcomes. Supply closed trades or one complete path at a time.

### consecutive_trade_runs

`consecutive_trade_runs(pnl: 'pd.Series') -> 'pd.Series'`

Signed streak length per trade. Winners positive, losses negative and flat trades reset to zero.

Example inputs include `pnl`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("consecutive_trade_runs")
direct = research.consecutive_trade_runs(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("consecutive_trade_runs", **inputs)
batch = research.run_many({"result": ("consecutive_trade_runs", inputs)})
result = batch["result"]
```

### exposure_time

`exposure_time(positions: 'pd.Series') -> 'float'`

Fraction of equally spaced periods with nonzero position, counting shorts as exposure.

Example inputs include `positions`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("exposure_time")
direct = research.exposure_time(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("exposure_time", **inputs)
batch = research.run_many({"result": ("exposure_time", inputs)})
result = batch["result"]
```

### maximum_adverse_excursion

`maximum_adverse_excursion(prices: 'pd.Series', entry: 'float', side: 'int' = 1) -> 'float'`

Worst unfavorable move as nonnegative fraction of entry. Use lows for longs, highs for shorts.

Example inputs include `prices`, `entry`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("maximum_adverse_excursion")
direct = research.maximum_adverse_excursion(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("maximum_adverse_excursion", **inputs)
batch = research.run_many({"result": ("maximum_adverse_excursion", inputs)})
result = batch["result"]
```

### maximum_favorable_excursion

`maximum_favorable_excursion(prices: 'pd.Series', entry: 'float', side: 'int' = 1) -> 'float'`

Largest favorable fraction of entry. Use highs for longs (+1), lows for shorts (-1).

Example inputs include `prices`, `entry`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("maximum_favorable_excursion")
direct = research.maximum_favorable_excursion(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("maximum_favorable_excursion", **inputs)
batch = research.run_many({"result": ("maximum_favorable_excursion", inputs)})
result = batch["result"]
```

### payoff_ratio

`payoff_ratio(pnl: 'pd.Series') -> 'float'`

Mean winner divided by absolute mean loser. Excludes flat trades. NaN if either side is absent.

Example inputs include `pnl`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("payoff_ratio")
direct = research.payoff_ratio(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("payoff_ratio", **inputs)
batch = research.run_many({"result": ("payoff_ratio", inputs)})
result = batch["result"]
```

### profit_factor

`profit_factor(pnl: 'pd.Series') -> 'float'`

Sum winners divided by absolute gross loss. Undefined without losing trades.

Example inputs include `pnl`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("profit_factor")
direct = research.profit_factor(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("profit_factor", **inputs)
batch = research.run_many({"result": ("profit_factor", inputs)})
result = batch["result"]
```

### r_multiple_distribution

`r_multiple_distribution(pnl: 'pd.Series', risk: 'pd.Series') -> 'pd.Series'`

Per-trade net outcome in multiples of positive initial cash risk, preserving trade order.

Example inputs include `pnl`, `risk`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("r_multiple_distribution")
direct = research.r_multiple_distribution(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("r_multiple_distribution", **inputs)
batch = research.run_many({"result": ("r_multiple_distribution", inputs)})
result = batch["result"]
```

### trade_capture_ratio

`trade_capture_ratio(prices: 'pd.Series', entry: 'float', side: 'int' = 1) -> 'float'`

Final signed return over maximum favorable return on a path ending with the exit fill.

Example inputs include `prices`, `entry`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("trade_capture_ratio")
direct = research.trade_capture_ratio(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("trade_capture_ratio", **inputs)
batch = research.run_many({"result": ("trade_capture_ratio", inputs)})
result = batch["result"]
```

### trade_cost_attribution

`trade_cost_attribution(gross: 'pd.Series', fees: 'pd.Series', slippage: 'pd.Series', funding: 'pd.Series') -> 'pd.DataFrame'`

Decompose aligned trade P&L into gross, signed costs and net. Costs paid are positive.

Example inputs include `gross`, `fees`, `slippage`, `funding`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("trade_cost_attribution")
direct = research.trade_cost_attribution(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("trade_cost_attribution", **inputs)
batch = research.run_many({"result": ("trade_cost_attribution", inputs)})
result = batch["result"]
```

### trade_duration_summary

`trade_duration_summary(opened: 'pd.DatetimeIndex', closed: 'pd.DatetimeIndex') -> 'pd.Series'`

Min, median, mean and max elapsed seconds for positionally paired entry and exit times.

Example inputs include `opened`, `closed`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("trade_duration_summary")
direct = research.trade_duration_summary(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("trade_duration_summary", **inputs)
batch = research.run_many({"result": ("trade_duration_summary", inputs)})
result = batch["result"]
```

### trade_expectancy

`trade_expectancy(pnl: 'pd.Series') -> 'float'`

Mean net P&L per closed trade including breakeven trades, in supplied units.

Example inputs include `pnl`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("trade_expectancy")
direct = research.trade_expectancy(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("trade_expectancy", **inputs)
batch = research.run_many({"result": ("trade_expectancy", inputs)})
result = batch["result"]
```

### trade_win_rate

`trade_win_rate(pnl: 'pd.Series') -> 'float'`

Fraction strictly profitable among all supplied closed trades, including flat trades.

Example inputs include `pnl`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("trade_win_rate")
direct = research.trade_win_rate(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("trade_win_rate", **inputs)
batch = research.run_many({"result": ("trade_win_rate", inputs)})
result = batch["result"]
```

## Validation

Post-sample evaluation tools. Returns are fractional excess returns per observation.

### backtest_overfitting_probability

`backtest_overfitting_probability(data: 'pd.DataFrame', blocks: 'int' = 4) -> 'float'`

Combinatorially symmetric cross-validation of strategy columns ranked by mean return.

Use equal contiguous blocks. Average tied in-sample winners and count out-of-sample
midranks at or below the median. Cost grows combinatorially, so at most 14 blocks.

Example inputs include `data`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("backtest_overfitting_probability")
direct = research.backtest_overfitting_probability(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("backtest_overfitting_probability", **inputs)
batch = research.run_many({"result": ("backtest_overfitting_probability", inputs)})
result = batch["result"]
```

### block_bootstrap_indices

`block_bootstrap_indices(n: 'int', block: 'int', replicates: 'int' = 1000, seed: 'int' = 0) -> 'np.ndarray'`

Circular moving-block bootstrap. Each seeded row indexes n observations with replacement.

Example inputs include `n`, `block`, `replicates`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("block_bootstrap_indices")
direct = research.block_bootstrap_indices(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("block_bootstrap_indices", **inputs)
batch = research.run_many({"result": ("block_bootstrap_indices", inputs)})
result = batch["result"]
```

### bootstrap_metric_interval

`bootstrap_metric_interval(returns: 'pd.Series', block: 'int' = 5, replicates: 'int' = 1000, confidence: 'float' = 0.95, seed: 'int' = 0, metric: 'str' = 'mean') -> 'pd.Series'`

Circular block-bootstrap percentile interval for the arithmetic mean or median of returns.

Example inputs include `returns`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("bootstrap_metric_interval")
direct = research.bootstrap_metric_interval(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("bootstrap_metric_interval", **inputs)
batch = research.run_many({"result": ("bootstrap_metric_interval", inputs)})
result = batch["result"]
```

### deflated_sharpe

`deflated_sharpe(returns: 'pd.Series', trials: 'int', sharpe_std: 'float') -> 'float'`

Bailey–López de Prado deflated Sharpe under a zero-mean null.

Supply effective independent trial count and cross-trial standard deviation of per-period
Sharpe ratios. Uses the expected maximum approximation and non-normal PSR adjustment.

Example inputs include `returns`, `trials`, `sharpe_std`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("deflated_sharpe")
direct = research.deflated_sharpe(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("deflated_sharpe", **inputs)
batch = research.run_many({"result": ("deflated_sharpe", inputs)})
result = batch["result"]
```

### embargo_mask

`embargo_mask(index: 'pd.DatetimeIndex', test_end: 'pd.Timestamp', bars: 'int') -> 'pd.Series'`

Flag the next bars observations strictly after the test boundary for exclusion.

Example inputs include `index`, `test_end`, `bars`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("embargo_mask")
direct = research.embargo_mask(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("embargo_mask", **inputs)
batch = research.run_many({"result": ("embargo_mask", inputs)})
result = batch["result"]
```

### minimum_track_record_length

`minimum_track_record_length(returns: 'pd.Series', benchmark: 'float' = 0.0, confidence: 'float' = 0.95) -> 'float'`

Minimum independent observations for target probabilistic Sharpe under fixed sample moments.

Uses Bailey–López de Prado PSR inversion. Returns infinity when benchmark is not exceeded.

Example inputs include `returns`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("minimum_track_record_length")
direct = research.minimum_track_record_length(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("minimum_track_record_length", **inputs)
batch = research.run_many({"result": ("minimum_track_record_length", inputs)})
result = batch["result"]
```

### multiple_testing_fdr

`multiple_testing_fdr(pvalues: 'pd.Series') -> 'pd.Series'`

Benjamini–Hochberg adjusted p-values, assuming independent or positively dependent tests.

Example inputs include `pvalues`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("multiple_testing_fdr")
direct = research.multiple_testing_fdr(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("multiple_testing_fdr", **inputs)
batch = research.run_many({"result": ("multiple_testing_fdr", inputs)})
result = batch["result"]
```

### out_of_sample_decay

`out_of_sample_decay(in_sample: 'float', out_of_sample: 'float') -> 'float'`

Decrease in a higher-is-better metric relative to absolute training magnitude. NaN at zero.

Example inputs include `in_sample`, `out_of_sample`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("out_of_sample_decay")
direct = research.out_of_sample_decay(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("out_of_sample_decay", **inputs)
batch = research.run_many({"result": ("out_of_sample_decay", inputs)})
result = batch["result"]
```

### parameter_stability_map

`parameter_stability_map(data: 'pd.DataFrame', radius: 'int' = 1) -> 'pd.DataFrame'`

Mean absolute deviation from each grid cell among its square neighbors, excluding itself.

Rows and columns represent ordered parameter levels. Lower values indicate flatter surfaces.

Example inputs include `data`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("parameter_stability_map")
direct = research.parameter_stability_map(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("parameter_stability_map", **inputs)
batch = research.run_many({"result": ("parameter_stability_map", inputs)})
result = batch["result"]
```

### probabilistic_sharpe

`probabilistic_sharpe(returns: 'pd.Series', benchmark: 'float' = 0.0) -> 'float'`

Bailey–López de Prado probability estimate for exceeding a per-period Sharpe benchmark.

Uses sample skew and excess kurtosis. Assumes independent excess returns, at least four.

Example inputs include `returns`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("probabilistic_sharpe")
direct = research.probabilistic_sharpe(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("probabilistic_sharpe", **inputs)
batch = research.run_many({"result": ("probabilistic_sharpe", inputs)})
result = batch["result"]
```

### purged_time_split

`purged_time_split(starts: 'pd.DatetimeIndex', ends: 'pd.DatetimeIndex', test_start: 'pd.Timestamp', test_end: 'pd.Timestamp') -> 'pd.DataFrame'`

Assign labels starting inside [test_start, test_end] to test. Exclude overlapping training spans.

If a test label ends past test_end the purge extends to its end. Train can include later rows.

Example inputs include `starts`, `ends`, `test_start`, `test_end`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("purged_time_split")
direct = research.purged_time_split(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("purged_time_split", **inputs)
batch = research.run_many({"result": ("purged_time_split", inputs)})
result = batch["result"]
```

### walk_forward_windows

`walk_forward_windows(n: 'int', train: 'int', test: 'int', gap: 'int' = 0) -> 'pd.DataFrame'`

Rolling fixed-length train and disjoint test slices as zero-based half-open integer bounds.

Omit an optional gap between sets and discard the final incomplete test.

Example inputs include `n`, `train`, `test`.

```python
import pandas as pd
from bamboo_ta import research
from bamboo_ta.research import example

inputs = example("walk_forward_windows")
direct = research.walk_forward_windows(**inputs)
frame = inputs.get("data", pd.DataFrame())
via_frame = frame.bta.research("walk_forward_windows", **inputs)
batch = research.run_many({"result": ("walk_forward_windows", inputs)})
result = batch["result"]
```
