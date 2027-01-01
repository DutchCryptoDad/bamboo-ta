"""Bamboo TA calculations for balance of power."""

# -*- coding: utf-8 -*-
# balance_of_power.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def balance_of_power(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    scalar: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Balance of Power (BOP)."""
    # Validate inputs (no minimum period needed)
    open_ = verify_series(open_, 1)
    high = verify_series(high, 1)
    low = verify_series(low, 1)
    close = verify_series(close, 1)
    offset = get_offset(offset)

    if open_ is None or high is None or low is None or close is None:
        return None

    # Calculate ranges
    high_low_range = high - low
    close_open_range = close - open_

    # Avoid division by zero (replace zeros with NaN)
    high_low_range = high_low_range.replace(0, np.nan)

    # Calculate Balance of Power
    result = scalar * close_open_range / high_low_range

    # Name result
    name = "BOP"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


balance_of_power.__doc__ = """
Name:
    Balance of Power (BOP)

Description:
    The Balance of Power (BOP) indicator measures the strength of buyers vs sellers
        by assessing the ability of each to push price to an extreme level. It is calculated
        by comparing the close and open prices relative to the high and low prices.

Formula:
    BOP = scalar * (Close - Open) / (High - Low)
        Interpretation:
        - Positive values: Buying pressure dominates (close > open)
        - Negative values: Selling pressure dominates (close < open)
        - Values near +1: Strong buying (close near high)
        - Values near -1: Strong selling (close near low)
        - Zero line crossings: Shift in market control
        The indicator shows the relative strength of buyers and sellers during each period.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.balance_of_power. See Description and More
    info for background and references.

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in BOP between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - scalar (float): Scale factor applied to the calculation. Default is 1.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``BOP``.

Column meaning + practical usage:
    BOP:
        Track changes in BOP between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['BOP'] = bta.balance_of_power(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.balance_of_power(df['open'], df['high'], df['low'], df['close'])
    df['custom_balance_of_power'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.balance_of_power(df['open'], df['high'], df['low'], df['close']).rename('balance_of_power_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.balance_of_power()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'BOP']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("balance_of_power", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    http://www.worden.com/TeleChartHelp/Content/Indicators/Balance_of_Power.htm
"""


def test():
    """
    Test function for the balance_of_power indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the balance_of_power indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["balance_of_power"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
