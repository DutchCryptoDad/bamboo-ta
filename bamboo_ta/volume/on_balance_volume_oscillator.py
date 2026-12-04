# -*- coding: utf-8 -*-
# on_balance_volume_oscillator.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def on_balance_volume_oscillator(
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """On Balance Volume (OBV) Oscillator."""
    min_period = length + 1
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if close is None or volume is None:
        return None

    original_index = close.index
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)

    change = close.diff()
    obv = np.where(
        change > 0,
        volume,
        np.where(change < 0, -volume, 0),
    )
    obv = pd.Series(obv, index=close.index).cumsum()
    ema_obv = obv.ewm(span=length, adjust=False).mean()
    obv_oscillator = obv - ema_obv

    name = "obv_oscillator"
    if prefix:
        name = f"{prefix}_{name}"
    obv_oscillator.name = name
    obv_oscillator.index = original_index

    fill_value = resolve_fillna(fillna)
    obv_oscillator = apply_offset_and_fill(obv_oscillator, offset=offset, fillna=fill_value)
    return obv_oscillator


on_balance_volume_oscillator.__doc__ = """
Name:
    On Balance Volume (OBV) Oscillator

Description:
    The On Balance Volume (OBV) Oscillator measures the difference between the OBV and its
        Exponential Moving Average (EMA). It helps in identifying trends and confirming price
        movements. An increasing OBV oscillator indicates buying pressure, while a decreasing
        one indicates selling pressure. Crossovers of the zero line can be used as potential
        trading signals.

        https://www.investopedia.com/terms/o/onbalancevolume.asp

Parameters:
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - length (int): Primary lookback length. Default is 20.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``obv_oscillator``.

Column meaning + practical usage:
    obv_oscillator:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['obv_oscillator'] = bta.on_balance_volume_oscillator(df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.on_balance_volume_oscillator(df['close'], df['volume'])
    df['custom_on_balance_volume_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.on_balance_volume_oscillator(df['close'], df['volume']).rename('on_balance_volume_oscillator_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'obv_oscillator']].dropna()

More info:
    https://www.investopedia.com/terms/o/onbalancevolume.asp
"""

def test():
    """
    Test function for the on_balance_volume_oscillator indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the on_balance_volume_oscillator indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['on_balance_volume_oscillator'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
