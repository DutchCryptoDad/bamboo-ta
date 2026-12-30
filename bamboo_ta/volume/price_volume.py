"""Bamboo TA calculations for price volume."""

# -*- coding: utf-8 -*-
# price_volume.py (refactored)

import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def price_volume(
    close: pd.Series,
    volume: pd.Series,
    signed: bool = False,
    column: str = "close",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Price Volume."""
    min_period = 2
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if close is None or volume is None:
        return None

    original_index = close.index
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)

    pvol = close * volume

    if signed:
        price_change = close.diff()
        sign = np.where(price_change >= 0, 1, -1)
        pvol = pvol * sign

    label = "pvol"
    if prefix:
        label = f"{prefix}_{label}"

    result = finalize_dataframe(
        pd.DataFrame({label: pvol}),
        offset=offset,
        fillna=fillna,
    )
    result.index = original_index

    return result


price_volume.__doc__ = """
Name:
    Price Volume

Description:
    Price-Volume (PVOL)

Sources:
    Bamboo TA implementation in bamboo_ta.volume.price_volume. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)
    pvol = close * volume
    price_change = close.diff()
    sign = np.where(price_change >= 0, 1, -1)
    pvol = pvol * sign

Availability:
    Leading missing rows on the default reference input: 0
    (pvol).

Interpretation:
    Use pvol as the Price Volume output. Compare consecutive valid observations on the
    original candle index.

Parameters:
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - signed (bool): Enable the signed option when true. Default is False.
    - column (str): Name of the input column. Default is 'close'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``pvol``.

Column meaning + practical usage:
    pvol:
        Use pvol as the Price Volume output. Compare consecutive valid observations on the
        original candle index.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.price_volume(df['close'], df['volume'])

    # Method 2: Access an individual output
    result = bta.price_volume(df['close'], df['volume'])
    primary = result['pvol']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

    # Method 3: Call through the pandas accessor
    result = df.bta.price_volume()

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("price_volume", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the price_volume indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the price_volume indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["price_volume"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
