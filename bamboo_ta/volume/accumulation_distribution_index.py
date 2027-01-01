"""Bamboo TA calculations for accumulation distribution index."""

# -*- coding: utf-8 -*-
# accumulation_distribution_index.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def accumulation_distribution_index(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Accumulation/Distribution Index (ADI)."""
    min_period = 2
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

    clv = ((close - low) - (high - close)) / price_range
    clv = clv.fillna(0.0)
    adi = (clv * volume).cumsum()

    name = "adi"
    if prefix:
        name = f"{prefix}_{name}"
    adi.name = name
    adi.index = original_index

    fill_value = resolve_fillna(fillna)
    adi = apply_offset_and_fill(adi, offset=offset, fillna=fill_value)
    return adi


accumulation_distribution_index.__doc__ = """
Name:
    Accumulation/Distribution Index (ADI)

Description:
    The ADI acts as a leading indicator of price movements. It is calculated using the
        high, low, close, and volume data. The indicator evaluates the relationship between
        price and volume, aiming to identify divergences that may precede price movements.

        https://www.investopedia.com/terms/a/accumulationdistribution.asp

Sources:
    Bamboo TA implementation in bamboo_ta.volume.accumulation_distribution_index. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    high = high.reset_index(drop=True)
    low = low.reset_index(drop=True)
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)
    price_range = high - low
    price_range = price_range.replace(0, np.nan)
    clv = (close - low - (high - close)) / price_range
    clv = clv.fillna(0.0)

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in adi between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``adi``.

Column meaning + practical usage:
    adi:
        Track changes in adi between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['adi'] = bta.accumulation_distribution_index(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.accumulation_distribution_index(df['high'], df['low'], df['close'], df['volume'])
    df['custom_accumulation_distribution_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.accumulation_distribution_index(df['high'], df['low'], df['close'], df['volume']).rename('accumulation_distribution_index_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'adi']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.accumulation_distribution_index()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("accumulation_distribution_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/a/accumulationdistribution.asp
"""


def test():
    """
    Test function for the accumulation_distribution_index indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the accumulation_distribution_index indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["accumulation_distribution_index"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
