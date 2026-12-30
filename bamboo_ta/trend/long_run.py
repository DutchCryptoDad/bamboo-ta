"""Bamboo TA calculations for long run."""

# -*- coding: utf-8 -*-
# long_run.py

import pandas as pd
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)


def long_run(
    fast: pd.Series,
    slow: pd.Series,
    length: int = 2,
    as_int: bool = True,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Long Run Indicator."""
    length = max(int(length), 1)
    fast = verify_series(fast, length)
    slow = verify_series(slow, length)
    offset = get_offset(offset)

    if fast is None or slow is None:
        return None

    fast_increasing = fast.diff(length) > 0
    slow_increasing = slow.diff(length) > 0
    slow_decreasing = slow.diff(length) < 0

    potential_bottom = fast_increasing & slow_decreasing
    both_increasing = fast_increasing & slow_increasing
    long_run_series = potential_bottom | both_increasing

    if as_int:
        long_run_series = long_run_series.astype(int)

    name = "long_run"
    if prefix:
        name = f"{prefix}_{name}"
    long_run_series.name = name

    fill_value = resolve_fillna(fillna, numeric_default=0 if as_int else None)
    long_run_series = apply_offset_and_fill(
        long_run_series,
        offset=offset,
        fillna=fill_value,
    )
    return long_run_series


long_run.__doc__ = """
Name:
    Long Run Indicator

Description:
    Flags potential bullish conditions when a fast Series is rising while a slow Series is
        falling (potential bottom) or both are rising simultaneously (ongoing uptrend).

Sources:
    Bamboo TA implementation in bamboo_ta.trend.long_run. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    fast_increasing = fast.diff(length) > 0
    slow_increasing = slow.diff(length) > 0
    slow_decreasing = slow.diff(length) < 0
    fill_value = resolve_fillna(fillna, numeric_default=0 if as_int else None)

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in long_run between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - fast (pandas.Series): Fast reference series.
    - slow (pandas.Series): Slow reference series.
    - length (int): Primary lookback length. Default is 2.
    - as_int (bool): Return integer flags for conditions. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``long_run``.

Column meaning + practical usage:
    long_run:
        Track changes in long_run between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['long_run'] = bta.long_run(df['close'].rolling(5).mean(), df['close'].rolling(20).mean())

    # Method 2: Named result and custom column
    result = bta.long_run(df['close'].rolling(5).mean(), df['close'].rolling(20).mean())
    df['custom_long_run'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.long_run(df['close'].rolling(5).mean(), df['close'].rolling(20).mean()).rename('long_run_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'long_run']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.long_run(fast=df['close'].rolling(5).mean(), slow=df['close'].rolling(20).mean())

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("long_run", alias="feature", fast=df['close'].rolling(5).mean(), slow=df['close'].rolling(20).mean())
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the long_run indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["long_run"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
