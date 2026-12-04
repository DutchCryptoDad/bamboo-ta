# -*- coding: utf-8 -*-
# acceleration_bands.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_sma,
    finalize_dataframe,
)


def acceleration_bands(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    c: float = 4.0,
    mamode: str = "sma",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Acceleration Bands."""
    min_period = max(length, 2)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    high_low_range = high - low
    high_low_range = high_low_range.where(high_low_range > 0, 0.0001)
    denom = (high + low).replace(0, np.nan)
    hl_ratio = (high_low_range / denom).fillna(0.0) * c

    lower_base = low * (1 - hl_ratio)
    upper_base = high * (1 + hl_ratio)

    mode = mamode.lower()
    if mode == "ema":
        lower = lower_base.ewm(span=length, adjust=False).mean()
        middle = close.ewm(span=length, adjust=False).mean()
        upper = upper_base.ewm(span=length, adjust=False).mean()
    elif mode == "sma":
        lower = calculate_sma(lower_base, length)
        middle = calculate_sma(close, length)
        upper = calculate_sma(upper_base, length)
    else:
        raise ValueError("mamode must be either 'sma' or 'ema'")

    columns = {
        "accbands_lower": lower,
        "accbands_middle": middle,
        "accbands_upper": upper,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(pd.DataFrame(columns), offset=offset, fillna=fillna)
    return result




acceleration_bands.__doc__ = """
Name:
    Acceleration Bands

Description:
    Acceleration Bands (ACCBANDS)

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - c (float): Controls the c calculation. Default is 4.0.
    - mamode (str): Controls the mamode calculation. Default is 'sma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``accbands_lower``, ``accbands_middle``, ``accbands_upper``.

Column meaning + practical usage:
    accbands_lower:
        Output component; interpret its level or state using the Description and Formula above.
    accbands_middle:
        Output component; interpret its level or state using the Description and Formula above.
    accbands_upper:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['accbands_lower', 'accbands_middle', 'accbands_upper']
    df[columns] = bta.acceleration_bands(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.acceleration_bands(df['high'], df['low'], df['close'])
    df['custom_accbands_lower'] = result['accbands_lower']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.acceleration_bands(df['high'], df['low'], df['close']).add_prefix('acceleration_bands_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'accbands_upper', 'accbands_lower']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """
    Test function for the acceleration_bands indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the acceleration_bands indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['acceleration_bands'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test() 
