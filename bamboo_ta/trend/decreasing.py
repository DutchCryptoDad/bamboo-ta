"""Bamboo TA calculations for decreasing."""

# -*- coding: utf-8 -*-
# decreasing.py

import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)


def decreasing(
    close: pd.Series,
    length: int = 1,
    strict: bool = False,
    as_int: bool = True,
    percent: float | None = None,
    drift: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Decreasing."""
    length = max(int(length), 1)
    strict = bool(strict)
    as_int = bool(as_int)
    drift = max(int(drift), 1)
    offset = get_offset(offset)

    close = verify_series(close, length + drift)
    if close is None:
        return None

    close = close.copy()
    if percent is not None and percent > 0:
        close_adjusted = (1 - 0.01 * percent) * close
    else:
        close_adjusted = close

    if strict:
        decreasing = close < close_adjusted.shift(drift)
        for i in range(2, length + 1):
            prev_idx = i - (drift + 1)
            curr_idx = i - drift
            decreasing = decreasing & (close.shift(prev_idx) < close_adjusted.shift(curr_idx))
        decreasing = decreasing.fillna(False)
    else:
        decreasing = close_adjusted.diff(length) < 0

    if as_int:
        decreasing = decreasing.astype(int)

    name = "decreasing"
    if prefix:
        name = f"{prefix}_{name}"
    decreasing.name = name

    fill_value = resolve_fillna(fillna, numeric_default=0 if as_int else None)
    decreasing = apply_offset_and_fill(decreasing, offset=offset, fillna=fill_value)
    return decreasing


decreasing.__doc__ = """
Name:
    Decreasing

Description:
    Decreasing Indicator.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.decreasing. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    strict = bool(strict)
    as_int = bool(as_int)
    drift = max(int(drift), 1)
    close_adjusted = (1 - 0.01 * percent) * close
    decreasing = close < close_adjusted.shift(drift)
    prev_idx = i - (drift + 1)
    curr_idx = i - drift
    decreasing = decreasing & (close.shift(prev_idx) < close_adjusted.shift(curr_idx))

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in decreasing between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 1.
    - strict (bool): Enable the strict option when true. Default is False.
    - as_int (bool): Return integer flags for conditions. Default is True.
    - percent (float | None): Used in percent > 0. Default is None.
    - drift (int): Distance in bars used for lagged comparisons. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``decreasing``.

Column meaning + practical usage:
    decreasing:
        Track changes in decreasing between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['decreasing'] = bta.decreasing(df['close'])

    # Method 2: Named result and custom column
    result = bta.decreasing(df['close'])
    df['custom_decreasing'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.decreasing(df['close']).rename('decreasing_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.decreasing()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'decreasing']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("decreasing", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the decreasing indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the decreasing indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["decreasing"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
