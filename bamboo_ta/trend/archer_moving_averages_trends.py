"""Bamboo TA calculations for archer moving averages trends."""

# -*- coding: utf-8 -*-
# archer_moving_averages_trends.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def _weighted_moving_average(series: pd.Series, length: int) -> pd.Series:
    """Classic linear weighted moving average."""
    weights = np.arange(1, length + 1, dtype=float)
    divisor = weights.sum()
    return series.rolling(window=length).apply(
        lambda values: np.dot(values, weights) / divisor,
        raw=True,
    )


def _compute_moving_average(
    series: pd.Series,
    length: int,
    ma_type: str,
) -> pd.Series:
    ma_type = ma_type.upper()
    if ma_type == "SMA":
        return series.rolling(window=length).mean()
    if ma_type == "EMA":
        return series.ewm(span=length, adjust=False).mean()
    if ma_type == "WMA":
        return _weighted_moving_average(series, length)
    raise ValueError(f"Unsupported moving average type: {ma_type}")


def archer_moving_averages_trends(
    close: pd.Series,
    fast_length: int = 8,
    slow_length: int = 21,
    lookback: int = 2,
    ma_type: str = "EMA",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Archer Moving Averages Trends."""
    fast_length = max(int(fast_length), 1)
    slow_length = max(int(slow_length), 1)
    lookback = max(int(lookback), 1)
    min_period = max(fast_length, slow_length) + lookback
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    close = close.copy()
    fast_ma = _compute_moving_average(close, fast_length, ma_type)
    slow_ma = _compute_moving_average(close, slow_length, ma_type)

    fast_increasing = fast_ma.diff(lookback) > 0
    slow_increasing = slow_ma.diff(lookback) > 0
    fast_above_slow = fast_ma > slow_ma
    long_run = (fast_increasing & slow_increasing & fast_above_slow).astype(int)

    fast_decreasing = fast_ma.diff(lookback) < 0
    slow_decreasing = slow_ma.diff(lookback) < 0
    fast_below_slow = fast_ma < slow_ma
    short_run = (fast_decreasing & slow_decreasing & fast_below_slow).astype(int)

    columns = {
        "amat_long": long_run,
        "amat_short": short_run,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )
    return result


archer_moving_averages_trends.__doc__ = """
Name:
    Archer Moving Averages Trends

Description:
    Archer Moving Averages Trends (AMAT).

Sources:
    Bamboo TA implementation in bamboo_ta.trend.archer_moving_averages_trends. See Description
    and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    fast_length = max(int(fast_length), 1)
    slow_length = max(int(slow_length), 1)
    lookback = max(int(lookback), 1)
    min_period = max(fast_length, slow_length) + lookback
    fast_ma = _compute_moving_average(close, fast_length, ma_type)
    slow_ma = _compute_moving_average(close, slow_length, ma_type)
    fast_increasing = fast_ma.diff(lookback) > 0
    slow_increasing = slow_ma.diff(lookback) > 0

Availability:
    Leading missing rows on the default reference input: 0
    (amat_long, amat_short).

Interpretation:
    Read amat_long alongside amat_short on the same row. The individual fields are described
    below.

Parameters:
    - close (pandas.Series): Closing prices.
    - fast_length (int): FAST window in bars. Default is 8.
    - slow_length (int): SLOW window in bars. Default is 21.
    - lookback (int): Number of bars to examine. Default is 2.
    - ma_type (str): Type of moving average used for smoothing. Default is 'EMA'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``amat_long``, ``amat_short``.

Column meaning + practical usage:
    amat_long:
        Calculation in local variables: (fast_increasing & slow_increasing &
        fast_above_slow).astype(int)
    amat_short:
        Calculation in local variables: (fast_decreasing & slow_decreasing &
        fast_below_slow).astype(int)

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['amat_long', 'amat_short']
    df[columns] = bta.archer_moving_averages_trends(df['close'])

    # Method 2: Named result and individual column access
    result = bta.archer_moving_averages_trends(df['close'])
    df['custom_amat_long'] = result['amat_long']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.archer_moving_averages_trends(df['close']).add_prefix('archer_moving_averages_trends_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.archer_moving_averages_trends()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'amat_long']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("archer_moving_averages_trends", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the archer_moving_averages_trends indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the archer_moving_averages_trends indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["archer_moving_averages_trends"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
