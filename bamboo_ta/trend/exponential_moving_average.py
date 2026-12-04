# -*- coding: utf-8 -*-
# exponential_moving_average.py
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_ema,
    apply_offset_and_fill,
    resolve_fillna,
)


def exponential_moving_average(
    close: pd.Series,
    length: int = 21,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Exponential Moving Average (EMA)."""
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    result = calculate_ema(close, span=length)

    name = "ema"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


exponential_moving_average.__doc__ = """
Name:
    Exponential Moving Average (EMA)

Description:
    The Exponential Moving Average is a type of weighted moving average that gives
        more weight to recent prices, making it more responsive to new information
        compared to the Simple Moving Average (SMA). The weighting decreases exponentially
        for older data points.

Formula:
    EMA(t) = Price(t) × α + EMA(t-1) × (1 - α)
        where α = 2 / (length + 1)
        Interpretation:
        - Trend Identification: Price above EMA suggests uptrend, below suggests downtrend
        - Support/Resistance: EMA acts as dynamic support in uptrends, resistance in downtrends
        - Crossovers: Price crossing above EMA can signal bullish momentum, crossing below bearish
        - Multiple EMAs: Shorter EMA crossing above longer EMA (golden cross) is bullish signal
        - Responsiveness: EMA reacts faster to price changes than SMA due to exponential weighting
        The EMA is widely used in trading systems, trend following strategies, and as a
        component in more complex indicators like MACD and PPO.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 21.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``ema``.

Column meaning + practical usage:
    ema:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['ema'] = bta.exponential_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.exponential_moving_average(df['close'])
    df['custom_exponential_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.exponential_moving_average(df['close']).rename('exponential_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.exponential_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'ema']].dropna()

More info:
    Standard technical analysis indicator
        Widely documented in technical analysis literature
"""

def test():
    """Test function for the exponential_moving_average indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['exponential_moving_average'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
