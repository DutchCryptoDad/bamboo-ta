# -*- coding: utf-8 -*-
# madrid_ribbon.py
"""Madrid Moving Average Ribbon Indicator"""

import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
    calculate_ema,
    calculate_sma,
)


def madrid_ribbon(
    close: pd.Series,
    exponential: bool = True,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Madrid Moving Average Ribbon (Madrid Ribbon)."""
    # Define the 18 MA periods
    periods = [5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 100]

    # Validate input using the longest period (100)
    min_period = 100
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    # Calculate all moving averages
    columns = {}
    for period in periods:
        if exponential:
            ma = calculate_ema(close, span=period)
        else:
            ma = calculate_sma(close, window=period)

        column_name = f"MADRID_{period}"
        columns[column_name] = ma

    # Apply prefix if provided
    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    # Create DataFrame and apply post-processing
    result = finalize_dataframe(pd.DataFrame(columns), offset=offset, fillna=fillna)
    return result


madrid_ribbon.__doc__ = """
Name:
    Madrid Moving Average Ribbon (Madrid Ribbon)

Description:
    The Madrid Moving Average Ribbon is a trend-following indicator that plots
        a series of 18 moving averages with periods ranging from 5 to 100. The ribbon
        of MAs provides a visual representation of trend direction, strength, and
        potential reversals.

Formula:
    For each period P in [5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 100]:
        If exponential=True:
        MA(P) = EMA(close, P)
        Else:
        MA(P) = SMA(close, P)
        Interpretation:
        - Trend Direction: When shorter MAs (5-45) are above longer MAs (50-100), the trend is bullish
        - Trend Strength: Wide ribbon spacing indicates strong trending, narrow spacing indicates consolidation
        - Potential Reversals: When shorter MAs cross below longer MAs (bearish) or above (bullish)
        - Support/Resistance: The ribbon acts as dynamic support in uptrends and resistance in downtrends
        - Entry/Exit Signals: Price crossing the ribbon can signal trend changes
        The indicator is best viewed with a dark background and provides an easy
        and fast way to determine trend direction and possible reversals.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.madrid_ribbon. See Description and More info
    for background and references.

Availability:
    Leading missing rows on the default reference input: 0
    (MADRID_5, MADRID_10, MADRID_15, MADRID_20, MADRID_25, MADRID_30, MADRID_35, MADRID_40,
    MADRID_45, MADRID_50, MADRID_55, MADRID_60, MADRID_65, MADRID_70, MADRID_75, MADRID_80,
    MADRID_85, MADRID_90, MADRID_100).

Interpretation:
    Read MADRID_5 alongside MADRID_10 on the same row. The individual fields are described
    below.

Parameters:
    - close (pandas.Series): Closing prices.
    - exponential (bool): Enable the exponential option when true. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``MADRID_5``, ``MADRID_10``, ``MADRID_15``, ``MADRID_20``, ``MADRID_25``, ``MADRID_30``, ``MADRID_35``, ``MADRID_40``, ``MADRID_45``, ``MADRID_50``, ``MADRID_55``, ``MADRID_60``, ``MADRID_65``, ``MADRID_70``, ``MADRID_75``, ``MADRID_80``, ``MADRID_85``, ``MADRID_90``, ``MADRID_100``.

Column meaning + practical usage:
    MADRID_5:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_10:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_15:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_20:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_25:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_30:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_35:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_40:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_45:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_50:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_55:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_60:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_65:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_70:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_75:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_80:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_85:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_90:
        Ribbon component for the indicated window. Compare shorter and longer windows.
    MADRID_100:
        Ribbon component for the indicated window. Compare shorter and longer windows.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['MADRID_5', 'MADRID_10', 'MADRID_15', 'MADRID_20', 'MADRID_25', 'MADRID_30', 'MADRID_35', 'MADRID_40', 'MADRID_45', 'MADRID_50', 'MADRID_55', 'MADRID_60', 'MADRID_65', 'MADRID_70', 'MADRID_75', 'MADRID_80', 'MADRID_85', 'MADRID_90', 'MADRID_100']
    df[columns] = bta.madrid_ribbon(df['close'])

    # Method 2: Named result and individual column access
    result = bta.madrid_ribbon(df['close'])
    df['custom_MADRID_5'] = result['MADRID_5']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.madrid_ribbon(df['close']).add_prefix('madrid_ribbon_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.madrid_ribbon()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'MADRID_5']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("madrid_ribbon", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    © Madrid : 141017TH2251
        Madrid Moving Average Ribbon indicator from TradingView
        Original Pine Script implementation (Rev. 210306SA1836)
"""


def test():
    """
    Test function for the madrid_ribbon indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the madrid_ribbon indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["madrid_ribbon"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
