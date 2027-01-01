"""Bamboo TA calculations for choppiness index."""

# -*- coding: utf-8 -*-
# choppiness_index.py

import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)


def choppiness_index(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    atr_length: int = 1,
    use_natural_log: bool = False,
    scalar: float = 100,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Choppiness Index."""
    length = max(int(length), 1)
    atr_length = max(int(atr_length), 1)
    scalar = float(scalar) if scalar else 100.0
    min_period = max(length, atr_length)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if any(series is None for series in (high, low, close)):
        return None

    high = high.copy()
    low = low.copy()
    close = close.copy()

    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

    atr = true_range.rolling(window=atr_length).mean()
    atr_sum = atr.rolling(window=length).sum()

    highest_high = high.rolling(window=length).max()
    lowest_low = low.rolling(window=length).min()
    range_diff = highest_high - lowest_low

    if use_natural_log:
        chop = scalar * (np.log(atr_sum) - np.log(range_diff)) / np.log(length)
    else:
        chop = scalar * (np.log10(atr_sum) - np.log10(range_diff)) / np.log10(length)

    name = "chop"
    if prefix:
        name = f"{prefix}_{name}"
    chop.name = name

    fill_value = resolve_fillna(fillna)
    chop = apply_offset_and_fill(chop, offset=offset, fillna=fill_value)
    return chop


choppiness_index.__doc__ = """
Name:
    Choppiness Index

Description:
    Choppiness Index (CHOP).

Sources:
    Bamboo TA implementation in bamboo_ta.trend.choppiness_index. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    atr_length = max(int(atr_length), 1)
    scalar = float(scalar) if scalar else 100.0
    min_period = max(length, atr_length)
    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = true_range.rolling(window=atr_length).mean()

Availability:
    Default reference input, before filling or shifting: 13 leading missing rows.

Interpretation:
    Track changes in chop between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - atr_length (int): Window for average true range in bars. Default is 1.
    - use_natural_log (bool): Enable the use natural log option when true. Default is False.
    - scalar (float): Scale factor applied to the calculation. Default is 100.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``chop``.

Column meaning + practical usage:
    chop:
        Choppiness Index, measuring path length relative to the price range.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['chop'] = bta.choppiness_index(df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.choppiness_index(df['high'], df['low'], df['close'])
    df['custom_choppiness_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.choppiness_index(df['high'], df['low'], df['close']).rename('choppiness_index_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'chop']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.choppiness_index()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("choppiness_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the choppiness_index indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the choppiness_index indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["choppiness_index"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
