"""Bamboo TA calculations for volume weighted macd."""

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
    prefix: str = "",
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

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.volume_weighted_macd. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    fast = int(fast) if fast and fast > 0 else 12
    slow = int(slow) if slow and slow > 0 else 26
    signal = int(signal) if signal and signal > 0 else 9
    fast_vwma = volume_weighted_moving_average(close, volume, length=fast)
    slow_vwma = volume_weighted_moving_average(close, volume, length=slow)
    vwmacd_line = fast_vwma - slow_vwma
    signal_line = volume_weighted_moving_average(vwmacd_line, volume, length=signal)
    histogram = vwmacd_line - signal_line

Availability:
    Leading missing rows on the default reference input: 25
    (VWMACD_12_26_9); 33 (VWMACDs_12_26_9, VWMACDh_12_26_9).

Interpretation:
    Read VWMACD_12_26_9 alongside VWMACDs_12_26_9 on the same row. The individual fields are
    described below.

Parameters:
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - fast (int): Fast window in bars. Default is 12.
    - slow (int): Slow window in bars. Default is 26.
    - signal (int): Signal smoothing window in bars. Default is 9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``VWMACD_12_26_9``, ``VWMACDs_12_26_9``, ``VWMACDh_12_26_9``.

Column meaning + practical usage:
    VWMACD_12_26_9:
        VWMACD (Volume Weighted MACD (VWMACD)). Access this field with result['VWMACD_12_26_9'].
    VWMACDs_12_26_9:
        VWMACDs (Volume Weighted MACD (VWMACD)). Access this field with
        result['VWMACDs_12_26_9'].
    VWMACDh_12_26_9:
        VWMACDh (Volume Weighted MACD (VWMACD)). Access this field with
        result['VWMACDh_12_26_9'].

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

    # Method 4: Call through the pandas accessor
    result = df.bta.volume_weighted_macd()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_weighted_macd", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.tradingview.com/script/NUs1Y5V7-Volume-Weighted-MACD/
"""


def test():
    """
    Test function for the volume_weighted_macd indicator.
    """
    from bamboo_ta import test_indicator

    test_indicator(globals()["volume_weighted_macd"])


if __name__ == "__main__":
    test()
