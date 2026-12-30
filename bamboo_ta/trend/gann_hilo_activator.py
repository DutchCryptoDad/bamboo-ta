"""Bamboo TA calculations for gann hilo activator."""

# -*- coding: utf-8 -*-
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    get_offset,
    verify_series,
    finalize_dataframe,
    calculate_sma,
    calculate_ema,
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
    prefix: str = "",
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

    close_values = close.to_numpy()
    high_ma_values = high_ma.to_numpy()
    hilo = np.full(m, np.nan)
    long_line = np.full(m, np.nan)
    low_ma_values = low_ma.to_numpy()
    short_line = np.full(m, np.nan)
    for i in range(1, m):
        if close_values[i] > high_ma_values[i - 1]:
            # Uptrend: use low MA
            hilo[i] = long_line[i] = low_ma_values[i]
        elif close_values[i] < low_ma_values[i - 1]:
            # Downtrend: use high MA
            hilo[i] = short_line[i] = high_ma_values[i]
        else:
            # Neutral: carry forward previous hilo value
            hilo[i] = hilo[i - 1]
            long_line[i] = short_line[i] = hilo[i - 1]

    # Naming to match pandas-ta
    _props = f"_{high_length}_{low_length}"
    df = pd.DataFrame(
        {
            f"{prefix}HILO{_props}": hilo,
            f"{prefix}HILOl{_props}": long_line,
            f"{prefix}HILOs{_props}": short_line,
        },
        index=close.index,
    )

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

Sources:
    Bamboo TA implementation in bamboo_ta.trend.gann_hilo_activator. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    _length = max(high_length, low_length)
    mamode = mamode.lower() if isinstance(mamode, str) else 'sma'
    high_ma = calculate_ema(high, high_length)
    low_ma = calculate_ema(low, low_length)
    high_ma = hull_moving_average(high, high_length)
    low_ma = hull_moving_average(low, low_length)
    high_ma = calculate_sma(high, high_length)
    low_ma = calculate_sma(low, low_length)

Availability:
    Leading missing rows on the default reference input: 21
    (HILO_13_21, HILOs_13_21); 29 (HILOl_13_21).

Interpretation:
    Read HILO_13_21 alongside HILOl_13_21 on the same row. The individual fields are described
    below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - high_length (int): HIGH window in bars. Default is 13.
    - low_length (int): LOW window in bars. Default is 21.
    - mamode (str): Moving average method used for smoothing. Default is 'sma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``HILO_13_21``, ``HILOl_13_21``, ``HILOs_13_21``.

Column meaning + practical usage:
    HILO_13_21:
        HILO (Gann HiLo Activator (HILO)). Access this field with result['HILO_13_21'].
    HILOl_13_21:
        HILOl (Gann HiLo Activator (HILO)). Access this field with result['HILOl_13_21'].
    HILOs_13_21:
        HILOs (Gann HiLo Activator (HILO)). Access this field with result['HILOs_13_21'].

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

    # Method 4: Call through the pandas accessor
    result = df.bta.gann_hilo_activator()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("gann_hilo_activator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.tradingview.com/script/XNQSLIYb-Gann-High-Low/
"""


def test():
    """
    Test function for the gann_hilo_activator indicator.
    """
    from bamboo_ta import test_indicator

    test_indicator(globals()["gann_hilo_activator"])


if __name__ == "__main__":
    test()
