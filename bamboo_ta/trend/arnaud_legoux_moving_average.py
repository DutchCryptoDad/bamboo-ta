"""Bamboo TA calculations for arnaud legoux moving average."""

# -*- coding: utf-8 -*-
# arnaud_legoux_moving_average.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)


def arnaud_legoux_moving_average(
    close: pd.Series,
    length: int = 10,
    sigma: float = 6.0,
    distribution_offset: float = 0.85,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Arnaud Legoux Moving Average."""
    length = max(int(length), 1)
    sigma = float(sigma) if sigma else 6.0
    distribution_offset = float(distribution_offset)
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    close = close.copy()
    m = distribution_offset * (length - 1)
    s = length / sigma if sigma != 0 else length

    idx = np.arange(length, dtype=float)
    weights = np.exp(-((idx - m) ** 2) / (2 * (s**2)))
    weights_sum = weights.sum()
    if weights_sum == 0:
        return None
    weights /= weights_sum

    alma = close.rolling(window=length).apply(
        lambda window: np.dot(window[::-1], weights),
        raw=True,
    )

    name = "alma"
    if prefix:
        name = f"{prefix}_{name}"
    alma.name = name

    fill_value = resolve_fillna(fillna)
    alma = apply_offset_and_fill(alma, offset=offset, fillna=fill_value)
    return alma


arnaud_legoux_moving_average.__doc__ = """
Name:
    Arnaud Legoux Moving Average

Description:
    Arnaud Legoux Moving Average (ALMA).

Sources:
    Bamboo TA implementation in bamboo_ta.trend.arnaud_legoux_moving_average. See Description
    and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    sigma = float(sigma) if sigma else 6.0
    distribution_offset = float(distribution_offset)
    m = distribution_offset * (length - 1)
    s = length / sigma if sigma != 0 else length
    idx = np.arange(length, dtype=float)
    weights = np.exp(-(idx - m) ** 2 / (2 * s ** 2))
    weights_sum = weights.sum()
    alma = close.rolling(window=length).apply(lambda window: np.dot(window[::-1], weights), raw=True)

Availability:
    Default reference input, before filling or shifting: 9 leading missing rows.

Interpretation:
    Track changes in alma between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - sigma (float): Used in sigma != 0. Default is 6.0.
    - distribution_offset (float): Used in distribution_offset * (length - 1). Default is 0.85.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``alma``.

Column meaning + practical usage:
    alma:
        Track changes in alma between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['alma'] = bta.arnaud_legoux_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.arnaud_legoux_moving_average(df['close'])
    df['custom_arnaud_legoux_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.arnaud_legoux_moving_average(df['close']).rename('arnaud_legoux_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.arnaud_legoux_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'alma']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("arnaud_legoux_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the arnaud_legoux_moving_average indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the arnaud_legoux_moving_average indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["arnaud_legoux_moving_average"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
