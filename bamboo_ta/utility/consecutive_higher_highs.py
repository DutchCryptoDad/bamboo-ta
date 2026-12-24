# -*- coding: utf-8 -*-
# consecutive_higher_highs.py
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def consecutive_higher_highs(
    high: pd.Series,
    length: int = 2,
    as_count: bool = False,
    column_name: str = "high",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Consecutive Higher Highs."""
    min_period = max(length + 1, 2)
    high = verify_series(high, min_period)
    offset = get_offset(offset)

    if high is None:
        return None

    higher = high > high.shift(1)

    if as_count:
        count = pd.Series(0, index=high.index, dtype=float)
        count_values = count.to_numpy(copy=True)
        higher_values = higher.to_numpy()
        for idx in range(1, len(high)):
            count_values[idx] = count_values[idx - 1] + 1 if higher_values[idx] else 0
        count.iloc[:] = count_values
        result = count
        base_name = f"consec_higher_{column_name}"
    else:
        rolling = (
            higher.rolling(window=length, min_periods=length)
            .min()
            .fillna(0.0)
        )
        result = rolling.astype(int)
        base_name = f"consec_higher_{column_name}_{length}"

    if prefix:
        base_name = f"{prefix}_{base_name}"
    result.name = base_name

    fill_value = resolve_fillna(fillna, numeric_default=0.0)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


consecutive_higher_highs.__doc__ = """
Name:
    Consecutive Higher Highs

Description:
    Flags when a series prints consecutive higher highs. When ``as_count=True`` the
        indicator returns the running count of higher highs. Otherwise it emits 1 once
        `length` consecutive higher highs are observed.

Parameters:
    - high (pandas.Series): High prices.
    - length (int): Primary lookback length. Default is 2.
    - as_count (bool): Controls the as count calculation. Default is False.
    - column_name (str): Controls the column name calculation. Default is 'high'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``consec_higher_high_2``.

Column meaning + practical usage:
    consec_higher_high_2:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['consec_higher_high_2'] = bta.consecutive_higher_highs(df['high'])

    # Method 2: Named result and custom column
    result = bta.consecutive_higher_highs(df['high'])
    df['custom_consecutive_higher_highs'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.consecutive_higher_highs(df['high']).rename('consecutive_higher_highs_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'consec_higher_high_2']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for consecutive_higher_highs."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['consecutive_higher_highs'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
