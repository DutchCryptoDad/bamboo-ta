# -*- coding: utf-8 -*-
# daily_log_return.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def daily_log_return(
    close: pd.Series,
    percent: bool = True,
    scalar: float = 100.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Daily Log Return."""
    close = verify_series(close, 2)
    offset = get_offset(offset)

    if close is None:
        return None

    log_price = np.log(close)
    result = log_price.diff()
    if percent:
        result = result * scalar

    name = "daily_log_return"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna, numeric_default=0.0)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


daily_log_return.__doc__ = """
Name:
    Daily Log Return

Description:
    Daily Log Return calculates the continuously compounded return between consecutive
        observations, i.e., ln(Pt / Pt-1). This representation is additive across time,
        making it convenient for statistical analysis, and is typically scaled by 100 to
        express the change as a percentage.

Parameters:
    - close (pandas.Series): Closing prices.
    - percent (bool): Controls the percent calculation. Default is True.
    - scalar (float): Controls the scalar calculation. Default is 100.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``daily_log_return``.

Column meaning + practical usage:
    daily_log_return:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['daily_log_return'] = bta.daily_log_return(df['close'])

    # Method 2: Named result and custom column
    result = bta.daily_log_return(df['close'])
    df['custom_daily_log_return'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.daily_log_return(df['close']).rename('daily_log_return_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.daily_log_return()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'daily_log_return']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for the daily_log_return indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['daily_log_return'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
