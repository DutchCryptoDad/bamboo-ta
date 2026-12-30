"""Bamboo TA calculations for chaikin money flow."""

# -*- coding: utf-8 -*-
# chaikin_money_flow.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def chaikin_money_flow(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    window: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Chaikin Money Flow (CMF)."""
    min_period = window + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if any(series is None for series in (high, low, close, volume)):
        return None

    original_index = close.index
    high = high.reset_index(drop=True)
    low = low.reset_index(drop=True)
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)

    price_range = high - low
    price_range = price_range.replace(0, np.nan)
    mfv = ((close - low) - (high - close)) / price_range
    mfv = mfv.fillna(0.0) * volume

    min_periods = 0 if (isinstance(fillna, bool) and fillna) else window
    cmf = (
        mfv.rolling(window, min_periods=min_periods).sum()
        / volume.rolling(window, min_periods=min_periods).sum()
    )

    name = "cmf"
    if prefix:
        name = f"{prefix}_{name}"
    cmf.name = name
    cmf.index = original_index

    fill_value = resolve_fillna(fillna)
    cmf = apply_offset_and_fill(cmf, offset=offset, fillna=fill_value)
    return cmf


chaikin_money_flow.__doc__ = """
Name:
    Chaikin Money Flow (CMF)

Description:
    The Chaikin Money Flow measures the amount of Money Flow Volume over a specific period.
        It combines price and volume to form an indicator used to measure buying and selling
        pressure. A positive value indicates buying pressure, while a negative value suggests
        selling pressure.

        https://www.investopedia.com/terms/c/chaikinmoneyflow.asp

Sources:
    Bamboo TA implementation in bamboo_ta.volume.chaikin_money_flow. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = window + 1
    high = high.reset_index(drop=True)
    low = low.reset_index(drop=True)
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)
    price_range = high - low
    price_range = price_range.replace(0, np.nan)
    mfv = (close - low - (high - close)) / price_range

Availability:
    Default reference input, before filling or shifting: 19 leading missing rows.

Interpretation:
    Track changes in cmf between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - window (int): Number of observations in the window. Default is 20.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``cmf``.

Column meaning + practical usage:
    cmf:
        Track changes in cmf between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['cmf'] = bta.chaikin_money_flow(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.chaikin_money_flow(df['high'], df['low'], df['close'], df['volume'])
    df['custom_chaikin_money_flow'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.chaikin_money_flow(df['high'], df['low'], df['close'], df['volume']).rename('chaikin_money_flow_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'cmf']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.chaikin_money_flow()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("chaikin_money_flow", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/c/chaikinmoneyflow.asp
"""


def test():
    """
    Test function for the chaikin_money_flow indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the chaikin_money_flow indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["chaikin_money_flow"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
