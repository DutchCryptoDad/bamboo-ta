# -*- coding: utf-8 -*-
# efficiency_ratio.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def efficiency_ratio(
    close: pd.Series,
    length: int = 10,
    drift: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Efficiency Ratio."""
    # Validate inputs
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None  # Insufficient data

    # Calculate net directional movement (absolute change over length periods)
    abs_diff = close.diff(length).abs()

    # Calculate total volatility (sum of absolute changes over rolling window)
    abs_volatility = close.diff(drift).abs()
    volatility_sum = abs_volatility.rolling(window=length).sum()

    # Calculate Efficiency Ratio: directional movement / total movement
    result = abs_diff / volatility_sum

    # Name result with parameters
    name = f"ER_{length}_{drift}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


efficiency_ratio.__doc__ = """
Name:
    Efficiency Ratio

Description:
    The Efficiency Ratio (ER) was developed by Perry J. Kaufman to measure market noise
        or volatility. It quantifies the efficiency of price movement by comparing the net
        directional movement to the total volatility over a specified period.

Formula:
    The indicator ranges from 0 to 1, where values close to 1 indicate a strong trend
        with minimal noise (efficient directional movement), and values close to 0 indicate
        a choppy market with high noise (inefficient random movement).
        It's often used to adjust the responsiveness of other indicators (like Kaufman's
        Adaptive Moving Average) based on market conditions.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - drift (int): Controls the drift calculation. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``ER_10_1``.

Column meaning + practical usage:
    ER_10_1:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['ER_10_1'] = bta.efficiency_ratio(df['close'])

    # Method 2: Named result and custom column
    result = bta.efficiency_ratio(df['close'])
    df['custom_efficiency_ratio'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.efficiency_ratio(df['close']).rename('efficiency_ratio_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.efficiency_ratio()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'ER_10_1']].dropna()

More info:
    https://www.investopedia.com/terms/k/kaufman-efficiency-ratio.asp
"""

def test():
    """
    Test function for the efficiency_ratio indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the efficiency_ratio indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['efficiency_ratio'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
