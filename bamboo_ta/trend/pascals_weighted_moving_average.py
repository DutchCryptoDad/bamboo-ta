"""Bamboo TA calculations for pascals weighted moving average."""

# -*- coding: utf-8 -*-
# pascals_weighted_moving_average.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)


def pascals_weighted_moving_average(
    close: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Pascal's Weighted Moving Average (PWMA)."""
    length = max(int(length), 1)
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    weights = pascals_triangle(length)
    pwma = np.full(len(close), np.nan)

    close_values = close.to_numpy()
    for i in range(length - 1, len(close)):
        window = close_values[i - length + 1 : i + 1]
        pwma[i] = np.dot(weights, window)

    series = pd.Series(pwma, index=close.index)
    name = "pwma"
    if prefix:
        name = f"{prefix}_{name}"
    series.name = name

    fill_value = resolve_fillna(fillna)
    series = apply_offset_and_fill(series, offset=offset, fillna=fill_value)
    return series


def pascals_triangle(n: int) -> np.ndarray:
    if n <= 0:
        return np.array([])
    if n == 1:
        return np.array([1.0])

    row = [1]
    for _ in range(n - 1):
        next_row = [1]
        for j in range(len(row) - 1):
            next_row.append(row[j] + row[j + 1])
        next_row.append(1)
        row = next_row
    row = np.array(row, dtype=float)
    return row / row.sum()


pascals_weighted_moving_average.__doc__ = """
Name:
    Pascal's Weighted Moving Average (PWMA)

Description:
    Weighted moving average using the normalized coefficients from Pascal's Triangle.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.pascals_weighted_moving_average. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    weights = pascals_triangle(length)
    close_values = close.to_numpy()
    pwma[i] = np.dot(weights, window)
    series = pd.Series(pwma, index=close.index)
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 9 leading missing rows.

Interpretation:
    Track changes in pwma between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``pwma``.

Column meaning + practical usage:
    pwma:
        Track changes in pwma between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['pwma'] = bta.pascals_weighted_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.pascals_weighted_moving_average(df['close'])
    df['custom_pascals_weighted_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.pascals_weighted_moving_average(df['close']).rename('pascals_weighted_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.pascals_weighted_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'pwma']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("pascals_weighted_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the pascals_weighted_moving_average indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["pascals_weighted_moving_average"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
