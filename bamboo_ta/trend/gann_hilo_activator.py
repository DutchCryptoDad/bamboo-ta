# -*- coding: utf-8 -*-
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    get_offset, 
    verify_series, 
    finalize_dataframe,
    calculate_sma,
    calculate_ema
)
from bamboo_ta.trend.hull_moving_average import hull_moving_average

def gann_hilo_activator(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    high_length: int = 13,
    low_length: int = 21,
    mamode: str = "sma",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = ""
) -> pd.DataFrame:
    """Gann HiLo Activator (HILO)."""
    _length = max(high_length, low_length)
    high = verify_series(high, _length)
    low = verify_series(low, _length)
    close = verify_series(close, _length)
    offset = get_offset(offset)
    mamode = mamode.lower() if isinstance(mamode, str) else "sma"

    if high is None or low is None or close is None:
        return None

    if mamode == "ema":
        high_ma = calculate_ema(high, high_length)
        low_ma = calculate_ema(low, low_length)
    elif mamode == "hma":
        high_ma = hull_moving_average(high, high_length)
        low_ma = hull_moving_average(low, low_length)
    else:  # sma
        high_ma = calculate_sma(high, high_length)
        low_ma = calculate_sma(low, low_length)

    # Match pandas-ta logic exactly
    m = close.size
    hilo = pd.Series(np.nan, index=close.index)
    long_line = pd.Series(np.nan, index=close.index)
    short_line = pd.Series(np.nan, index=close.index)

    for i in range(1, m):
        # Use .iat for fast scalar access
        if close.iat[i] > high_ma.iat[i - 1]:
            # Uptrend: use low MA
            hilo.iat[i] = long_line.iat[i] = low_ma.iat[i]
        elif close.iat[i] < low_ma.iat[i - 1]:
            # Downtrend: use high MA
            hilo.iat[i] = short_line.iat[i] = high_ma.iat[i]
        else:
            # Neutral: carry forward previous hilo value
            hilo.iat[i] = hilo.iat[i - 1]
            long_line.iat[i] = short_line.iat[i] = hilo.iat[i - 1]

    # Naming to match pandas-ta
    _props = f"_{high_length}_{low_length}"
    hilo.name = f"{prefix}HILO{_props}"
    long_line.name = f"{prefix}HILOl{_props}"
    short_line.name = f"{prefix}HILOs{_props}"

    df = pd.DataFrame({
        hilo.name: hilo,
        long_line.name: long_line,
        short_line.name: short_line
    })

    return finalize_dataframe(df, offset=offset, fillna=fillna)


gann_hilo_activator.__doc__ = """
Name:
    Gann HiLo Activator (HILO)

Description:
    The Gann High Low Activator Indicator was created by Robert Krausz.
        It is a moving average based trend indicator consisting of two different
        moving averages (tracked for highs and lows).
        The indicator tracks both curves. The close of the bar defines which
        of the two gets plotted. Increasing the lengths is better for longer
        trend trades, and decreasing is better for short-term trades.

        https://www.tradingview.com/script/XNQSLIYb-Gann-High-Low/

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - high_length (int): Controls the high length calculation. Default is 13.
    - low_length (int): Controls the low length calculation. Default is 21.
    - mamode (str): Controls the mamode calculation. Default is 'sma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``HILO_13_21``, ``HILOl_13_21``, ``HILOs_13_21``.

Column meaning + practical usage:
    HILO_13_21:
        Output component; interpret its level or state using the Description and Formula above.
    HILOl_13_21:
        Output component; interpret its level or state using the Description and Formula above.
    HILOs_13_21:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['HILO_13_21', 'HILOl_13_21', 'HILOs_13_21']
    df[columns] = bta.gann_hilo_activator(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.gann_hilo_activator(df['high'], df['low'], df['close'])
    df['custom_HILO_13_21'] = result['HILO_13_21']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.gann_hilo_activator(df['high'], df['low'], df['close']).add_prefix('gann_hilo_activator_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'HILO_13_21']].dropna()

More info:
    https://www.tradingview.com/script/XNQSLIYb-Gann-High-Low/
"""

def test():
    """
    Test function for the gann_hilo_activator indicator.
    """
    from bamboo_ta import test_indicator
    test_indicator(globals()['gann_hilo_activator'])

if __name__ == "__main__":
    test()
