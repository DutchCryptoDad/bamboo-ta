# -*- coding: utf-8 -*-
# bollinger_trend.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)


def bollinger_trend(
    close: pd.Series,
    short_length: int = 20,
    long_length: int = 50,
    std_dev: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Bollinger Trend Indicator."""
    short_length = max(int(short_length), 1)
    long_length = max(int(long_length), 1)
    min_period = max(short_length, long_length)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    close = close.copy()
    short_middle = close.rolling(window=short_length).mean()
    short_std = close.rolling(window=short_length).std()
    short_upper = short_middle + short_std * std_dev
    short_lower = short_middle - short_std * std_dev

    long_middle = close.rolling(window=long_length).mean()
    long_std = close.rolling(window=long_length).std()
    long_upper = long_middle + long_std * std_dev
    long_lower = long_middle - long_std * std_dev

    bbtrend = (
        (np.abs(short_lower - long_lower) - np.abs(short_upper - long_upper))
        / short_middle
        * 100
    )
    bbtrend = bbtrend.replace([np.inf, -np.inf], np.nan).fillna(0.0)

    name = "bbtrend"
    if prefix:
        name = f"{prefix}_{name}"
    bbtrend.name = name

    fill_value = resolve_fillna(fillna)
    bbtrend = apply_offset_and_fill(bbtrend, offset=offset, fillna=fill_value)
    return bbtrend


bollinger_trend.__doc__ = """
Name:
    Bollinger Trend Indicator

Description:
    The Bollinger Trend Indicator calculates the trend based on the difference
        between short and long Bollinger Bands.

        https://www.tradingview.com/script/UtMK7hNw-Bollinger-Trend/

Parameters:
    - close (pandas.Series): Closing prices.
    - short_length (int): Controls the short length calculation. Default is 20.
    - long_length (int): Controls the long length calculation. Default is 50.
    - std_dev (float): Controls the std dev calculation. Default is 2.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``bbtrend``.

Column meaning + practical usage:
    bbtrend:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['bbtrend'] = bta.bollinger_trend(df['close'])

    # Method 2: Named result and custom column
    result = bta.bollinger_trend(df['close'])
    df['custom_bollinger_trend'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.bollinger_trend(df['close']).rename('bollinger_trend_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.bollinger_trend()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'bbtrend']].dropna()

More info:
    https://www.tradingview.com/script/UtMK7hNw-Bollinger-Trend/
"""

def test():
    """
    Test function for the bollinger_trend indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the bollinger_trend indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['bollinger_trend'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
