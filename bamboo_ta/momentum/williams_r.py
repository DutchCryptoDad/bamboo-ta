# -*- coding: utf-8 -*-
# williams_r.py (refactored)
import pandas as pd
from bamboo_ta.utils import verify_series, get_offset


def williams_r(high: pd.Series, low: pd.Series, close: pd.Series,
               length: int = 14, offset: int = 0, fillna: float = None) -> pd.Series:
    """Williams %R."""
    # Validate inputs
    high = verify_series(high, length)
    low = verify_series(low, length)
    close = verify_series(close, length)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return

    # Calculate rolling highest high and lowest low
    highest_high = high.rolling(window=length).max()
    lowest_low = low.rolling(window=length).min()

    # Calculate Williams %R
    result = -100 * (highest_high - close) / (highest_high - lowest_low)

    # Apply offset
    if offset != 0:
        result = result.shift(offset)

    # Fill NaN values
    if fillna is not None:
        result = result.fillna(fillna)

    # Name result with parameters
    result.name = f"WILLR_{length}"
    return result


williams_r.__doc__ = """
Name:
    Williams %R

Description:
    Williams %R is a momentum indicator that measures overbought and oversold levels.
        It is essentially the inverse of the Stochastic Oscillator, ranging from -100 to 0
        instead of 0 to 100.

Formula:
    %R = -100 * (Highest High - Close) / (Highest High - Lowest Low)
        Interpretation:
        - Values from -20 to 0: Overbought (potential sell signal)
        - Values from -100 to -80: Oversold (potential buy signal)
        - Values from -50 to -20: Neutral uptrend
        - Values from -80 to -50: Neutral downtrend
        The indicator helps identify potential reversal points and trend strength.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (float): Optional missing-value fill directive. Default is None.

Returns:
    pd.Series: Values named ``WILLR_14``.

Column meaning + practical usage:
    WILLR_14:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['WILLR_14'] = bta.williams_r(df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.williams_r(df['high'], df['low'], df['close'])
    df['custom_williams_r'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.williams_r(df['high'], df['low'], df['close']).rename('williams_r_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'WILLR_14']].dropna()

More info:
    https://www.investopedia.com/terms/w/williamsr.asp
        https://www.tradingview.com/support/solutions/43000501985/
"""

def test():
    """
    Test function for the williams_r indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the williams_r indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['williams_r'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
