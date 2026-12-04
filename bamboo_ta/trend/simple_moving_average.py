# -*- coding: utf-8 -*-
# simple_moving_average.py
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_sma,
    apply_offset_and_fill,
    resolve_fillna,
)


def simple_moving_average(
    close: pd.Series,
    length: int = 21,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Simple Moving Average (SMA)."""
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    result = calculate_sma(close, length)

    name = "sma"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


simple_moving_average.__doc__ = """
Name:
    Simple Moving Average (SMA)

Description:
    The Simple Moving Average is the arithmetic mean of the last N closing prices.
        It gives equal weight to all prices in the period, making it smoother but less
        responsive to recent price changes compared to the Exponential Moving Average (EMA).

Formula:
    SMA = (P1 + P2 + P3 + ... + Pn) / n
        where P = price, n = length
        Interpretation:
        - Trend Identification: Price above SMA suggests uptrend, below suggests downtrend
        - Support/Resistance: SMA acts as dynamic support in uptrends, resistance in downtrends
        - Crossovers: Price crossing above SMA can signal bullish momentum, crossing below bearish
        - Multiple SMAs: Shorter SMA crossing above longer SMA is a bullish signal (golden cross)
        - Smoothness: SMA is smoother than EMA but slower to respond to price changes
        Common periods: 20 (monthly), 50 (quarterly), 200 (yearly) on daily charts.
        The SMA is one of the most widely used technical indicators for trend analysis.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 21.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``sma``.

Column meaning + practical usage:
    sma:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['sma'] = bta.simple_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.simple_moving_average(df['close'])
    df['custom_simple_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.simple_moving_average(df['close']).rename('simple_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.simple_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'sma']].dropna()

More info:
    Standard technical analysis indicator
        Classic tool in technical analysis literature
"""

def test():
    """Test function for the simple_moving_average indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['simple_moving_average'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
