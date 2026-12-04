# -*- coding: utf-8 -*-
# t3_average.py
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_ema,
    apply_offset_and_fill,
    resolve_fillna,
)


def t3_average(
    close: pd.Series,
    length: int = 5,
    b: float = 0.7,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """T3 Average."""
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    xe1 = calculate_ema(close, span=length)
    xe2 = calculate_ema(xe1, span=length)
    xe3 = calculate_ema(xe2, span=length)
    xe4 = calculate_ema(xe3, span=length)
    xe5 = calculate_ema(xe4, span=length)
    xe6 = calculate_ema(xe5, span=length)

    c1 = -b**3
    c2 = 3 * b * b + 3 * b**3
    c3 = -6 * b * b - 3 * b - 3 * b**3
    c4 = 1 + 3 * b + 3 * b * b + b**3

    t3 = c1 * xe6 + c2 * xe5 + c3 * xe4 + c4 * xe3
    t3.name = "t3_average"

    if prefix:
        t3.name = f"{prefix}_{t3.name}"

    fill_value = resolve_fillna(fillna)
    t3 = apply_offset_and_fill(t3, offset=offset, fillna=fill_value)
    return t3


t3_average.__doc__ = """
Name:
    T3 Average

Description:
    T3 Average (Tillson)

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 5.
    - b (float): Controls the b calculation. Default is 0.7.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``t3_average``.

Column meaning + practical usage:
    t3_average:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['t3_average'] = bta.t3_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.t3_average(df['close'])
    df['custom_t3_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.t3_average(df['close']).rename('t3_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.t3_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 't3_average']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for the t3_average indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['t3_average'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
