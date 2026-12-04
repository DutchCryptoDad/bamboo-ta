# -*- coding: utf-8 -*-
# commodity_channel_index.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_sma,
    apply_offset_and_fill,
    resolve_fillna,
)


def commodity_channel_index(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    constant: float = 0.015,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Commodity Channel Index (CCI)."""
    # Validate inputs
    high = verify_series(high, length)
    low = verify_series(low, length)
    close = verify_series(close, length)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    # Calculate typical price
    typical_price = (high + low + close) / 3

    # Calculate SMA of typical price using shared utility
    mean_tp = calculate_sma(typical_price, length)

    # Calculate Mean Absolute Deviation (MAD)
    # MAD is the average distance between each value and the mean
    mad_tp = typical_price.rolling(window=length).apply(
        lambda x: np.mean(np.abs(x - np.mean(x))), raw=True
    )

    # Calculate CCI
    result = (typical_price - mean_tp) / (constant * mad_tp)

    # Apply offset
    if offset != 0:
        result = result.shift(offset)

    # Fill NaN values
    if fillna is not None:
        result = result.fillna(fillna)

    # Name result with parameter
    name = f"CCI_{length}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


commodity_channel_index.__doc__ = """
Name:
    Commodity Channel Index (CCI)

Description:
    The Commodity Channel Index (CCI) is a momentum-based oscillator used to help
        determine when an investment vehicle is reaching a condition of being overbought
        or oversold. It is also used to assess price trend direction and strength.
        CCI measures the current price level relative to an average price level over a
        given period of time. The indicator fluctuates above or below zero, moving
        between overbought and oversold conditions.

Formula:
    Typical Price (TP) = (High + Low + Close) / 3
        SMA_TP = SMA(TP, length)
        MAD = Mean Absolute Deviation from SMA_TP
        CCI = (TP - SMA_TP) / (constant * MAD)
        Interpretation:
        - Values > +100: Overbought conditions (strong upward movement)
        - Values < -100: Oversold conditions (strong downward movement)
        - Values between -100 and +100: Normal trading range
        - Crossovers of ±100 levels: Potential trend changes
        - The constant 0.015 ensures ~70-80% of values fall between ±100

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - constant (float): Controls the constant calculation. Default is 0.015.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``CCI_14``.

Column meaning + practical usage:
    CCI_14:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['CCI_14'] = bta.commodity_channel_index(df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.commodity_channel_index(df['high'], df['low'], df['close'])
    df['custom_commodity_channel_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.commodity_channel_index(df['high'], df['low'], df['close']).rename('commodity_channel_index_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'CCI_14']].dropna()

More info:
    https://www.investopedia.com/terms/c/commoditychannelindex.asp
"""

def test():
    """
    Test function for the commodity_channel_index indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the commodity_channel_index indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['commodity_channel_index'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
