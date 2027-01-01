"""Bamboo TA calculations for short run."""

# -*- coding: utf-8 -*-
# short_run.py

import pandas as pd
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    verify_series,
)


def short_run(
    fast: pd.Series,
    slow: pd.Series,
    length: int = 2,
    as_int: bool = True,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Short Run Indicator."""
    length = max(int(length), 1)
    fast = verify_series(fast, length)
    slow = verify_series(slow, length)
    offset = get_offset(offset)

    if fast is None or slow is None:
        return None

    fast_decreasing = fast.diff(length) < 0
    slow_increasing = slow.diff(length) > 0
    slow_decreasing = slow.diff(length) < 0

    potential_top = fast_decreasing & slow_increasing
    both_decreasing = fast_decreasing & slow_decreasing
    short_run_series = potential_top | both_decreasing

    if as_int:
        short_run_series = short_run_series.astype(int)

    name = "short_run"
    if prefix:
        name = f"{prefix}_{name}"
    short_run_series.name = name

    short_run_series = apply_offset_and_fill(
        short_run_series,
        offset=offset,
        fillna=fillna,
    )
    return short_run_series


short_run.__doc__ = """
Name:
    Short Run Indicator

Description:
    Flags potential bearish conditions when a fast Series decreases while the slow Series
        rises (potential top) or both are falling.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.short_run. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    fast_decreasing = fast.diff(length) < 0
    slow_increasing = slow.diff(length) > 0
    slow_decreasing = slow.diff(length) < 0

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in short_run between valid observations. Preserve missing values when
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
    pd.Series: Values named ``short_run``.

Column meaning + practical usage:
    short_run:
        Track changes in short_run between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['short_run'] = bta.short_run(df['close'].rolling(5).mean(), df['close'].rolling(20).mean())

    # Method 2: Named result and custom column
    result = bta.short_run(df['close'].rolling(5).mean(), df['close'].rolling(20).mean())
    df['custom_short_run'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.short_run(df['close'].rolling(5).mean(), df['close'].rolling(20).mean()).rename('short_run_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'short_run']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.short_run(fast=df['close'].rolling(5).mean(), slow=df['close'].rolling(20).mean())

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("short_run", alias="feature", fast=df['close'].rolling(5).mean(), slow=df['close'].rolling(20).mean())
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the short_run indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["short_run"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
