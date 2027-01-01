"""Bamboo TA calculations for sequential weighted moving average."""

# -*- coding: utf-8 -*-
# sequential_weighted_moving_average.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)


def sequential_weighted_moving_average(
    close: pd.Series,
    length: int = 10,
    asc: bool = True,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Sequential Weighted Moving Average (SWMA)."""
    length = max(int(length), 1)
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    weights = symmetric_triangle(length, weighted=True, asc=asc)
    swma = np.full(len(close), np.nan)

    close_values = close.to_numpy()
    for i in range(length - 1, len(close)):
        window = close_values[i - length + 1 : i + 1]
        swma[i] = np.dot(weights, window)

    swma_series = pd.Series(swma, index=close.index)
    name = "swma"
    if prefix:
        name = f"{prefix}_{name}"
    swma_series.name = name

    fill_value = resolve_fillna(fillna)
    swma_series = apply_offset_and_fill(swma_series, offset=offset, fillna=fill_value)
    return swma_series


def symmetric_triangle(length: int, weighted: bool = False, asc: bool = True) -> np.ndarray:
    if length <= 0:
        return np.array([])
    if length == 1:
        return np.array([1.0])

    if length % 2 == 0:
        first_half = np.arange(1, length // 2 + 1, dtype=float)
        second_half = np.arange(length // 2, 0, -1, dtype=float)
        triangle = np.concatenate([first_half, second_half])
    else:
        first_half = np.arange(1, length // 2 + 1, dtype=float)
        second_half = np.arange(length // 2 + 1, 0, -1, dtype=float)
        triangle = np.concatenate([first_half, second_half])

    if not asc:
        triangle = triangle[::-1]

    if weighted:
        triangle = triangle / triangle.sum()
    return triangle


sequential_weighted_moving_average.__doc__ = """
Name:
    Sequential Weighted Moving Average (SWMA)

Description:
    Weighted moving average based on a symmetric triangle distribution. Optionally flips the
        weights for ascending/descending emphasis.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.sequential_weighted_moving_average. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    weights = symmetric_triangle(length, weighted=True, asc=asc)
    close_values = close.to_numpy()
    swma[i] = np.dot(weights, window)
    swma_series = pd.Series(swma, index=close.index)
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 9 leading missing rows.

Interpretation:
    Track changes in swma between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - asc (bool): Used in symmetric_triangle(length, weighted=True, asc=asc). Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``swma``.

Column meaning + practical usage:
    swma:
        Track changes in swma between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['swma'] = bta.sequential_weighted_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.sequential_weighted_moving_average(df['close'])
    df['custom_sequential_weighted_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.sequential_weighted_moving_average(df['close']).rename('sequential_weighted_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.sequential_weighted_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'swma']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("sequential_weighted_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the sequential_weighted_moving_average indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["sequential_weighted_moving_average"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
