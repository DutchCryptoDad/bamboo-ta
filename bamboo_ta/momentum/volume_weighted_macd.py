# -*- coding: utf-8 -*-
import pandas as pd
from bamboo_ta.utils import get_offset, verify_series, finalize_dataframe
from bamboo_ta.trend.volume_weighted_moving_average import volume_weighted_moving_average

def volume_weighted_macd(
    close: pd.Series,
    volume: pd.Series,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = ""
) -> pd.DataFrame:
    """Volume Weighted MACD (VWMACD)."""
    fast = int(fast) if fast and fast > 0 else 12
    slow = int(slow) if slow and slow > 0 else 26
    signal = int(signal) if signal and signal > 0 else 9
    if slow < fast:
        fast, slow = slow, fast

    close = verify_series(close, max(fast, slow, signal))
    volume = verify_series(volume, max(fast, slow, signal))
    offset = get_offset(offset)

    if close is None or volume is None:
        return None

    fast_vwma = volume_weighted_moving_average(close, volume, length=fast)
    slow_vwma = volume_weighted_moving_average(close, volume, length=slow)

    vwmacd_line = fast_vwma - slow_vwma

    signal_line = volume_weighted_moving_average(vwmacd_line, volume, length=signal)

    histogram = vwmacd_line - signal_line

    _props = f"_{fast}_{slow}_{signal}"
    vwmacd_line.name = f"{prefix}VWMACD{_props}"
    signal_line.name = f"{prefix}VWMACDs{_props}"
    histogram.name = f"{prefix}VWMACDh{_props}"

    data = {
        vwmacd_line.name: vwmacd_line,
        signal_line.name: signal_line,
        histogram.name: histogram,
    }
    df = pd.DataFrame(data)

    return finalize_dataframe(df, offset=offset, fillna=fillna)


volume_weighted_macd.__doc__ = """
Name:
    Volume Weighted MACD (VWMACD)

Description:
    Volume Weighted MACD is a variation of the traditional MACD that
            incorporates volume into the calculation. It uses Volume Weighted Moving
            Averages (VWMA) instead of EMAs to give more weight to periods with
            higher volume.

            https://www.tradingview.com/script/NUs1Y5V7-Volume-Weighted-MACD/

Parameters:
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - fast (int): Controls the fast calculation. Default is 12.
    - slow (int): Controls the slow calculation. Default is 26.
    - signal (int): Controls the signal calculation. Default is 9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``VWMACD_12_26_9``, ``VWMACDs_12_26_9``, ``VWMACDh_12_26_9``.

Column meaning + practical usage:
    VWMACD_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.
    VWMACDs_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.
    VWMACDh_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['VWMACD_12_26_9', 'VWMACDs_12_26_9', 'VWMACDh_12_26_9']
    df[columns] = bta.volume_weighted_macd(df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.volume_weighted_macd(df['close'], df['volume'])
    df['custom_VWMACD_12_26_9'] = result['VWMACD_12_26_9']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.volume_weighted_macd(df['close'], df['volume']).add_prefix('volume_weighted_macd_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'VWMACD_12_26_9']].dropna()

More info:
    https://www.tradingview.com/script/NUs1Y5V7-Volume-Weighted-MACD/
"""

def test():
    """
    Test function for the volume_weighted_macd indicator.
    """
    from bamboo_ta import test_indicator
    test_indicator(globals()['volume_weighted_macd'])

if __name__ == "__main__":
    test()
