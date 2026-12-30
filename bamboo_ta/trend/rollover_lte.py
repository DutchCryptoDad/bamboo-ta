"""Closed-bar Rollover Lte calculation for Expansion 004."""
import numpy as np
import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def rollover_lte(
    close: pd.Series,
    length1: int = 20,
    length2: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    positive(length1=length1, length2=length2)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    roll_price1 = close.shift(length1)
    roll_price2 = close.shift(length2)
    roll_ma1 = mean(close, length1)
    roll_ma2 = mean(close, length2)
    roll_strength = (close - roll_price1) + (close - roll_price2)
    roll_upper = np.maximum(np.maximum(roll_price1, roll_price2), np.maximum(roll_ma1, roll_ma2))
    roll_lower = np.minimum(np.minimum(roll_price1, roll_price2), np.minimum(roll_ma1, roll_ma2))
    result = pd.DataFrame({
        "roll_price1": roll_price1,
        "roll_price2": roll_price2,
        "roll_ma1": roll_ma1,
        "roll_ma2": roll_ma2,
        "roll_strength": roll_strength,
        "roll_upper": roll_upper,
        "roll_lower": roll_lower,
    }, index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


rollover_lte.__doc__ = """
Name:
    Rollover Lte

Description:
    Closed-bar calculations for Rollover LTE.
    First finite candle on the reference path (one-based): roll_price1=21, roll_price2=51, roll_ma1=20, roll_ma2=50, roll_strength=51, roll_upper=51, roll_lower=51.

Sources:
    Skipper86, Pine Script v5, archive 3377, revision 3386 (MPL-2.0).
    https://www.tradingview.com/script/7DU3M38z-Rollover-LTE/

Formula:
    Compare current price with two past prices. Bound the lagged prices and their two moving averages.

Parameters:
    - close (pd.Series): Candle close values.
    - length1 (int): Length1 in bars. Default is 20.
    - length2 (int): Length2 in bars. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns roll_price1, roll_price2, roll_ma1, roll_ma2, roll_strength, roll_upper, roll_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['roll_price1', 'roll_price2', 'roll_ma1', 'roll_ma2', 'roll_strength', 'roll_upper', 'roll_lower']] = bta.rollover_lte(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.rollover_lte(length1=23, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rollover_lte)


if __name__ == "__main__":
    test()
