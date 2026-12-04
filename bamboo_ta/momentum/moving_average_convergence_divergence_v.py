# -*- coding: utf-8 -*-
# moving_average_convergence_divergence_v.py
import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_ema,
    finalize_dataframe,
)


def macd_v(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    short_window: int = 12,
    long_window: int = 26,
    atr_window: int = 26,
    signal_window: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """MACD-V (Volatility Normalized MACD)."""
    min_period = max(short_window, long_window, atr_window, signal_window)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    fast = calculate_ema(close, span=short_window)
    slow = calculate_ema(close, span=long_window)
    macd_line = fast - slow

    high_low = high - low
    high_close = (high - close.shift()).abs()
    low_close = (low - close.shift()).abs()
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / atr_window, adjust=False).mean()
    macd_v_line = (macd_line / atr.replace(0, np.nan)) * 100

    signal_line = calculate_ema(macd_v_line, span=signal_window)

    result = pd.DataFrame({
        'macd_v': macd_v_line,
        'macd_v_signal': signal_line,
    })

    if prefix:
        result = result.rename(columns={col: f"{prefix}_{col}" for col in result.columns})

    return finalize_dataframe(result, offset=offset, fillna=fillna)


macd_v.__doc__ = """
Name:
    MACD-V (Volatility Normalized MACD)

Description:
    Normalizes the traditional MACD by ATR to account for volatility,
        producing a momentum reading expressed in percentage terms.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - short_window (int): Controls the short window calculation. Default is 12.
    - long_window (int): Controls the long window calculation. Default is 26.
    - atr_window (int): Controls the atr window calculation. Default is 26.
    - signal_window (int): Controls the signal window calculation. Default is 9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``macd_v``, ``macd_v_signal``.

Column meaning + practical usage:
    macd_v:
        Output component; interpret its level or state using the Description and Formula above.
    macd_v_signal:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['macd_v', 'macd_v_signal']
    df[columns] = bta.macd_v(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.macd_v(df['high'], df['low'], df['close'])
    df['custom_macd_v'] = result['macd_v']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.macd_v(df['high'], df['low'], df['close']).add_prefix('macd_v_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'macd_v']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Run macd_v through the shared indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['macd_v'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
