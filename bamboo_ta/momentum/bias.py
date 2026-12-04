# -*- coding: utf-8 -*-
# bias.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_sma,
    calculate_ema,
    apply_offset_and_fill,
    resolve_fillna,
)


def bias(
    close: pd.Series,
    length: int = 26,
    mamode: str = "sma",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Bias."""
    # Validate inputs
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None  # Insufficient data

    # Calculate the moving average based on the selected mode
    if mamode.lower() == "sma":
        ma = calculate_sma(close, length)
    elif mamode.lower() == "ema":
        ma = calculate_ema(close, span=length)
    else:
        raise ValueError("mamode must be either 'sma' or 'ema'")

    # Calculate BIAS: percentage deviation from MA
    result = (close / ma) - 1

    # Name result with parameters
    name = f"BIAS_{length}_{mamode.upper()}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


bias.__doc__ = """
Name:
    Bias

Description:
    The Bias indicator measures the percentage deviation of the current price from a
        moving average. It helps identify potential overbought or oversold conditions when
        the price deviates significantly from the moving average.

Formula:
    This indicator is popular among Asian traders and is sometimes used to identify
        market extremes. Positive values indicate price is above the MA, negative values
        indicate price is below the MA.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 26.
    - mamode (str): Controls the mamode calculation. Default is 'sma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``BIAS_26_SMA``.

Column meaning + practical usage:
    BIAS_26_SMA:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['BIAS_26_SMA'] = bta.bias(df['close'])

    # Method 2: Named result and custom column
    result = bta.bias(df['close'])
    df['custom_bias'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.bias(df['close']).rename('bias_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.bias()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'BIAS_26_SMA']].dropna()

More info:
    Popular indicator used in Asian markets for trend deviation analysis
"""

def test():
    """
    Test function for the bias indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the bias indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['bias'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
