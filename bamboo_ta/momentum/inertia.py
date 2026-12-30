"""Bamboo TA calculations for inertia."""

# -*- coding: utf-8 -*-
# inertia.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta._rolling import _linear_endpoint
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def inertia(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    rvi_length: int = 14,
    swma_length: int = 4,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Inertia."""
    # Validate inputs
    min_period = length + rvi_length + swma_length
    open_ = verify_series(open_, min_period)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if open_ is None or high is None or low is None or close is None:
        return

    # Calculate RVI first
    close_open_range = close - open_
    high_low_range = high - low

    # Handle potential division by zero
    high_low_range = high_low_range.replace(0, np.nan)

    # Apply SWMA
    co_swma = symmetrically_weighted_ma(close_open_range, swma_length)
    hl_swma = symmetrically_weighted_ma(high_low_range, swma_length)

    # Calculate the sum over the specified period
    co_sum = co_swma.rolling(window=rvi_length).sum()
    hl_sum = hl_swma.rolling(window=rvi_length).sum()

    # Calculate RVI
    rvi = co_sum / hl_sum

    # Calculate Inertia using Linear Regression
    inertia_val = linear_regression(rvi, length)

    # Name result with parameters
    name = f"INERTIA_{length}_{rvi_length}"
    if prefix:
        name = f"{prefix}_{name}"
    inertia_val.name = name

    fill_value = resolve_fillna(fillna)
    inertia_val = apply_offset_and_fill(inertia_val, offset=offset, fillna=fill_value)
    return inertia_val


def symmetrically_weighted_ma(series, length):
    """Calculate Symmetrically Weighted Moving Average"""
    weights = None
    if length == 4:
        weights = np.array([1 / 6, 2 / 6, 2 / 6, 1 / 6])
    else:
        half = length // 2
        if length % 2 == 0:
            weights = np.concatenate([np.arange(1, half + 1), np.arange(half, 0, -1)])
        else:
            mid = (length + 1) // 2
            weights = np.concatenate(
                [np.arange(1, mid), np.array([mid]), np.arange(mid - 1, 0, -1)]
            )
        weights = weights / weights.sum()

    result = series.rolling(window=length).apply(
        lambda x: np.sum(x * weights[: len(x)]) if len(x) == length else np.nan, raw=True
    )

    return result


def linear_regression(series, length):
    """Calculate linear regression line endpoint (forecast) for each window"""
    if length < 2:
        return pd.Series(np.nan, index=series.index)
    endpoint = _linear_endpoint(length)
    result = series.rolling(length).apply(endpoint, raw=True)
    result.name = None
    return result


inertia.__doc__ = """
Name:
    Inertia

Description:
    Inertia was developed by Donald Dorsey and was introduced in his article in
        September 1995. It combines the Relative Vigor Index (RVI) with a Least Squares
        Moving Average (LSQRMA) to create a momentum oscillator that attempts to identify
        the "inertia" of price movement.

Formula:
    1. Calculate RVI:
        - Close-Open range smoothed with SWMA
        - High-Low range smoothed with SWMA
        - RVI = Sum(SWMA(Close-Open), rvi_length) / Sum(SWMA(High-Low), rvi_length)
        2. Apply Linear Regression to RVI over 'length' periods
        The indicator is essentially the RVI smoothed by the Least Squares Moving Average.
        Interpretation:
        - Values > 50: Positive inertia (bullish momentum)
        - Values < 50: Negative inertia (bearish momentum)
        - Crossovers of 50 line: Trend changes
        - Best used with trend confirmation

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.inertia. See Description and More info for
    background and references.

Availability:
    Default reference input, before filling or shifting: 35 leading missing rows.

Interpretation:
    Track changes in INERTIA_20_14 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - rvi_length (int): RVI window in bars. Default is 14.
    - swma_length (int): SWMA window in bars. Default is 4.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``INERTIA_20_14``.

Column meaning + practical usage:
    INERTIA_20_14:
        Track changes in INERTIA_20_14 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['INERTIA_20_14'] = bta.inertia(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.inertia(df['open'], df['high'], df['low'], df['close'])
    df['custom_inertia'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.inertia(df['open'], df['high'], df['low'], df['close']).rename('inertia_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.inertia()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'INERTIA_20_14']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("inertia", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/r/relative_vigor_index.asp
"""


def test():
    """
    Test function for the inertia indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the inertia indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["inertia"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
