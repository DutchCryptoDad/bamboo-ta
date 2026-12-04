# -*- coding: utf-8 -*-
# stochastic_rsi.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)
from bamboo_ta.momentum.relative_strength_index import relative_strength_index


def stochastic_rsi(
    close: pd.Series,
    length_rsi: int = 14,
    length_stoch: int = 14,
    smooth_k: int = 3,
    smooth_d: int = 3,
    mamode: str = "sma",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Stochastic Rsi."""
    min_period = max(length_rsi, length_stoch, smooth_k, smooth_d)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    rsi = relative_strength_index(close, period=length_rsi)
    lowest_rsi = rsi.rolling(window=length_stoch).min()
    highest_rsi = rsi.rolling(window=length_stoch).max()
    rsi_range = np.maximum(highest_rsi - lowest_rsi, 1e-10)
    stoch = 100 * (rsi - lowest_rsi) / rsi_range

    mode = mamode.lower()
    if mode == "ema":
        stoch_k = stoch.ewm(span=smooth_k, adjust=False).mean()
        stoch_d = stoch_k.ewm(span=smooth_d, adjust=False).mean()
    else:
        stoch_k = stoch.rolling(window=smooth_k).mean()
        stoch_d = stoch_k.rolling(window=smooth_d).mean()

    columns = {
        f"STOCHRSI_K_{length_rsi}_{length_stoch}_{smooth_k}": stoch_k,
        f"STOCHRSI_D_{length_rsi}_{length_stoch}_{smooth_d}": stoch_d,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


stochastic_rsi.__doc__ = """
Name:
    Stochastic Rsi

Description:
    Stochastic RSI

Parameters:
    - close (pandas.Series): Closing prices.
    - length_rsi (int): Controls the length rsi calculation. Default is 14.
    - length_stoch (int): Controls the length stoch calculation. Default is 14.
    - smooth_k (int): Controls the smooth k calculation. Default is 3.
    - smooth_d (int): Controls the smooth d calculation. Default is 3.
    - mamode (str): Controls the mamode calculation. Default is 'sma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``STOCHRSI_K_14_14_3``, ``STOCHRSI_D_14_14_3``.

Column meaning + practical usage:
    STOCHRSI_K_14_14_3:
        Output component; interpret its level or state using the Description and Formula above.
    STOCHRSI_D_14_14_3:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['STOCHRSI_K_14_14_3', 'STOCHRSI_D_14_14_3']
    df[columns] = bta.stochastic_rsi(df['close'])

    # Method 2: Named result and individual column access
    result = bta.stochastic_rsi(df['close'])
    df['custom_STOCHRSI_K_14_14_3'] = result['STOCHRSI_K_14_14_3']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.stochastic_rsi(df['close']).add_prefix('stochastic_rsi_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.stochastic_rsi()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'STOCHRSI_K_14_14_3']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """
    Test function for the stochastic_rsi indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the stochastic_rsi indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['stochastic_rsi'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
