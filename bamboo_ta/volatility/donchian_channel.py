"""Bamboo TA calculations for donchian channel."""

# -*- coding: utf-8 -*-
# donchian_channel.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def donchian_channel(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series | None = None,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Donchian Channel."""
    high = verify_series(high, length)
    low = verify_series(low, length)
    source_close = verify_series(close, length) if close is not None else None
    offset = get_offset(offset)

    if high is None or low is None:
        return None

    upper = high.rolling(window=length).max()
    lower = low.rolling(window=length).min()
    middle = (upper + lower) / 2.0

    denom = (
        source_close.replace(0, np.nan) if source_close is not None else middle.replace(0, np.nan)
    )
    width = (upper - lower) / denom

    columns = {
        "dc_upper": upper,
        "dc_middle": middle,
        "dc_lower": lower,
        "dc_width": width,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(pd.DataFrame(columns), offset=offset, fillna=fillna)
    return result


donchian_channel.__doc__ = """
Name:
    Donchian Channel

Description:
    The Donchian Channel is a volatility indicator composed of three lines:
        an upper band, a middle band, and a lower band. The upper band represents
        the highest price of a security over a specified period, while the lower band
        represents the lowest price. The middle band is simply the average of the
        upper and lower bands.
        Donchian Channels are used to identify potential breakouts, determine market
        volatility, and identify trend strength. They are particularly popular in trend-following
        systems like the Turtle Trading system.

        https://www.investopedia.com/terms/d/donchianchannels.asp

Sources:
    Bamboo TA implementation in bamboo_ta.volatility.donchian_channel. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    upper = high.rolling(window=length).max()
    lower = low.rolling(window=length).min()
    middle = (upper + lower) / 2.0
    denom = source_close.replace(0, np.nan) if source_close is not None else middle.replace(0, np.nan)
    width = (upper - lower) / denom

Availability:
    Leading missing rows on the default reference input: 19
    (dc_upper, dc_middle, dc_lower, dc_width).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series | None): Closing prices. Default is None.
    - length (int): Primary lookback length. Default is 20.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``dc_upper``, ``dc_middle``, ``dc_lower``, ``dc_width``.

Column meaning + practical usage:
    dc_upper:
        Upper boundary. Compare the input with this level to identify excursions above the band.
    dc_middle:
        Central reference line for measuring displacement within the channel.
    dc_lower:
        Lower boundary. Compare the input with this level to identify excursions below the band.
    dc_width:
        Band separation. Compare successive values to track expansion and contraction.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['dc_upper', 'dc_middle', 'dc_lower', 'dc_width']
    df[columns] = bta.donchian_channel(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.donchian_channel(df['high'], df['low'])
    df['custom_dc_upper'] = result['dc_upper']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.donchian_channel(df['high'], df['low']).add_prefix('donchian_channel_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'dc_upper', 'dc_lower']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.donchian_channel()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("donchian_channel", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/d/donchianchannels.asp
"""


def test():
    """
    Test function for the donchian_channel indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the donchian_channel indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["donchian_channel"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
