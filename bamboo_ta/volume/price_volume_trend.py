# -*- coding: utf-8 -*-
# price_volume_trend.py (refactored)

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def price_volume_trend(
    close: pd.Series,
    volume: pd.Series,
    fillna: bool = False,
    smoothing_factor: int | None = None,
    signal_type: str = "SMA",
    signal_length: int = 21,
    dropnans: bool = False,
    offset: int = 0,
    prefix: str = "",
) -> pd.DataFrame:
    """Price Volume Trend."""
    min_period = signal_length + 1
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if close is None or volume is None:
        return None

    original_index = close.index
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)

    pct_change = close.pct_change().fillna(0)
    pvt = (pct_change * volume).cumsum()

    if smoothing_factor:
        min_periods = 0 if fillna else smoothing_factor
        pvt = pvt.rolling(smoothing_factor, min_periods=min_periods).mean()

    signal_type_u = signal_type.upper()
    if signal_type_u == "SMA":
        pvt_signal = pvt.rolling(
            window=signal_length, min_periods=1 if fillna else signal_length
        ).mean()
    elif signal_type_u == "EMA":
        pvt_signal = pvt.ewm(
            span=signal_length, adjust=False, min_periods=1 if fillna else signal_length
        ).mean()
    else:
        raise ValueError("signal_type must be either 'SMA' or 'EMA'")

    columns = {
        "price_volume_trend": pvt,
        "signal": pvt_signal,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )
    result.index = original_index

    if dropnans:
        result = result.dropna()

    return result


price_volume_trend.__doc__ = """
Name:
    Price Volume Trend

Description:
    Price Volume Trend

Parameters:
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - fillna (bool): Optional missing-value fill directive. Default is False.
    - smoothing_factor (int | None): Controls the smoothing factor calculation. Default is None.
    - signal_type (str): Controls the signal type calculation. Default is 'SMA'.
    - signal_length (int): Controls the signal length calculation. Default is 21.
    - dropnans (bool): Controls the dropnans calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``price_volume_trend``, ``signal``.

Column meaning + practical usage:
    price_volume_trend:
        Output component; interpret its level or state using the Description and Formula above.
    signal:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.price_volume_trend(df['close'], df['volume'])

    # Method 2: Access an individual output
    result = bta.price_volume_trend(df['close'], df['volume'])
    primary = result['price_volume_trend']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for price_volume_trend."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['price_volume_trend'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as err:
        print(f"Error during testing: {err}")


if __name__ == "__main__":
    test()
