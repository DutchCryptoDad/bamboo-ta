"""Bamboo TA calculations for bollinger bands."""

# -*- coding: utf-8 -*-
# bollinger_bands.py

import pandas as pd
from bamboo_ta._rolling import _rolling_reduce
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def bollinger_bands(
    close: pd.Series,
    length: int = 20,
    std_dev: float = 2.0,
    ddof: int = 0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
    *,
    stable: bool = False,
) -> pd.DataFrame:
    """Bollinger Bands (BBANDS)."""
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    middle = close.rolling(window=length).mean()
    if stable and ddof < length:
        stdev = _rolling_reduce(close, length, lambda block: block.std(axis=1, ddof=ddof))
    else:
        stdev = close.rolling(window=length).std(ddof=ddof)
    upper = middle + std_dev * stdev
    lower = middle - std_dev * stdev

    columns = {
        "bb_upper": upper,
        "bb_middle": middle,
        "bb_lower": lower,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(pd.DataFrame(columns), offset=offset, fillna=fillna)
    return result


bollinger_bands.__doc__ = """
Name:
    Bollinger Bands (BBANDS)

Description:
    Bollinger Bands consist of a moving average (middle band) plus an upper and lower
        band offset by a multiple of the rolling standard deviation. They highlight
        volatility expansion/contraction and potential overbought/oversold extremes.

Sources:
    Bamboo TA implementation in bamboo_ta.volatility.bollinger_bands. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    middle = close.rolling(window=length).mean()
    stdev = _rolling_reduce(close, length, lambda block: block.std(axis=1, ddof=ddof))
    stdev = close.rolling(window=length).std(ddof=ddof)
    upper = middle + std_dev * stdev
    lower = middle - std_dev * stdev

Availability:
    Leading missing rows on the default reference input: 19
    (bb_upper, bb_middle, bb_lower).

Interpretation:
    The middle line tracks the rolling mean. Compare close with the outer bands and monitor
    the spread between them for changes in volatility.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - std_dev (float): Distance in standard deviations. Default is 2.0.
    - stable (bool): Recompute deviation from each complete finite window to avoid accumulated variance error. Default is False.
    - ddof (int): Degrees of freedom subtracted from the sample size in the divisor. Default is 0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``bb_upper``, ``bb_middle``, ``bb_lower``.

Column meaning + practical usage:
    bb_upper:
        Upper boundary. Compare the input with this level to identify excursions above the band.
    bb_middle:
        Central reference line for measuring displacement within the channel.
    bb_lower:
        Lower boundary. Compare the input with this level to identify excursions below the band.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['bb_upper', 'bb_middle', 'bb_lower']
    df[columns] = bta.bollinger_bands(df['close'])

    # Method 2: Named result and individual column access
    result = bta.bollinger_bands(df['close'])
    df['custom_bb_upper'] = result['bb_upper']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.bollinger_bands(df['close']).add_prefix('bollinger_bands_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.bollinger_bands()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'bb_upper', 'bb_lower']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("bollinger_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the bollinger_bands indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the bollinger_bands indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["bollinger_bands"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
