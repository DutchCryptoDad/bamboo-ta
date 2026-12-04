# -*- coding: utf-8 -*-
# percent_return.py
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def percent_return(
    close: pd.Series,
    length: int = 1,
    cumulative: bool = False,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Percent Return."""
    min_period = 2 if cumulative else max(length, 1) + 1
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    if cumulative:
        base = close.iloc[0]
        if base == 0:
            result = close.copy() * 0.0
        else:
            result = (close / base) - 1
    else:
        result = close.pct_change(periods=length)

    name = "cum_percent_return" if cumulative else "percent_return"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna, numeric_default=0.0)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


percent_return.__doc__ = """
Name:
    Percent Return

Description:
    Calculates either period-over-period percentage returns or cumulative returns
        relative to the first observation.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 1.
    - cumulative (bool): Controls the cumulative calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``percent_return``.

Column meaning + practical usage:
    percent_return:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['percent_return'] = bta.percent_return(df['close'])

    # Method 2: Named result and custom column
    result = bta.percent_return(df['close'])
    df['custom_percent_return'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.percent_return(df['close']).rename('percent_return_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.percent_return()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'percent_return']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for percent_return."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['percent_return'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
