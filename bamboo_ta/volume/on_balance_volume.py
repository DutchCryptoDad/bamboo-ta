# -*- coding: utf-8 -*-
# on_balance_volume.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def on_balance_volume(
    close: pd.Series,
    volume: pd.Series,
    signal_type: str = "SMA",
    signal_length: int = 21,
    show_signal: bool = True,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """On Balance Volume (OBV)."""
    min_period = signal_length + 1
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

    if show_signal:
        if signal_type.upper() == "EMA":
            signal = obv.ewm(span=signal_length, adjust=False).mean()
        elif signal_type.upper() == "SMA":
            signal = obv.rolling(window=signal_length, min_periods=1).mean()
        else:
            raise ValueError(f"Invalid signal_type: {signal_type}. Use 'EMA' or 'SMA'.")
    else:
        signal = pd.Series(np.nan, index=close.index)

    columns = {
        "obv": obv,
        "signal": signal,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )
    result.index = original_index

    return result


on_balance_volume.__doc__ = """
Name:
    On Balance Volume (OBV)

Description:
    The On Balance Volume (OBV) indicator measures buying and selling pressure by accumulating
        volume based on price movements. When the close price is higher than the previous close,
        the volume is added to the OBV; when lower, it's subtracted. Rising OBV indicates buying
        pressure, and falling OBV suggests selling pressure. This implementation includes an
        optional signal line for additional trend confirmation.

        https://www.investopedia.com/terms/o/onbalancevolume.asp

Parameters:
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - signal_type (str): Controls the signal type calculation. Default is 'SMA'.
    - signal_length (int): Controls the signal length calculation. Default is 21.
    - show_signal (bool): Controls the show signal calculation. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``obv``, ``signal``.

Column meaning + practical usage:
    obv:
        Output component; interpret its level or state using the Description and Formula above.
    signal:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.on_balance_volume(df['close'], df['volume'])

    # Method 2: Access an individual output
    result = bta.on_balance_volume(df['close'], df['volume'])
    primary = result['obv']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    https://www.investopedia.com/terms/o/onbalancevolume.asp
"""

def test():
    """
    Test function for the on_balance_volume indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the on_balance_volume indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['on_balance_volume'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
