# -*- coding: utf-8 -*-
# linear_regression_slope.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    finalize_dataframe,
)


def linear_regression_slope(
    close: pd.Series,
    curve_length: int = 50,
    slope_length: int = 5,
    signal_length: int = 13,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Linear Regression Slope."""
    min_period = max(curve_length, slope_length, signal_length) + 1
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    def regression_endpoint(window: np.ndarray) -> float:
        if len(window) < 2:
            return np.nan
        x = np.arange(len(window))
        slope, intercept = np.polyfit(x, window, 1)
        return intercept + slope * (len(window) - 1)

    lrc = close.rolling(window=curve_length).apply(regression_endpoint, raw=True)
    lrs = lrc.diff()
    slrs = lrs.ewm(span=slope_length, adjust=False).mean()
    alrs = slrs.rolling(window=signal_length).mean()

    uacce = (slrs > alrs) & (slrs > 0)
    dacce = (slrs < alrs) & (slrs < 0)

    trend = pd.Series(0, index=close.index, dtype=int)
    trend.loc[uacce] = 1
    trend.loc[dacce] = -1

    columns = {
        "lrs": lrs,
        "slrs": slrs,
        "alrs": alrs,
        "trend": trend,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
        string_columns={"trend"},
    )
    return result


linear_regression_slope.__doc__ = """
Name:
    Linear Regression Slope

Description:
    Implements the UCSgears Linear Regression Slope indicator (TradingView) with a
        regression curve, slope, EMA smoothing, signal SMA, and trend states.

Parameters:
    - close (pandas.Series): Closing prices.
    - curve_length (int): Controls the curve length calculation. Default is 50.
    - slope_length (int): Controls the slope length calculation. Default is 5.
    - signal_length (int): Controls the signal length calculation. Default is 13.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``lrs``, ``slrs``, ``alrs``, ``trend``.

Column meaning + practical usage:
    lrs:
        Output component; interpret its level or state using the Description and Formula above.
    slrs:
        Output component; interpret its level or state using the Description and Formula above.
    alrs:
        Output component; interpret its level or state using the Description and Formula above.
    trend:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['lrs', 'slrs', 'alrs', 'trend']
    df[columns] = bta.linear_regression_slope(df['close'])

    # Method 2: Named result and individual column access
    result = bta.linear_regression_slope(df['close'])
    df['custom_lrs'] = result['lrs']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.linear_regression_slope(df['close']).add_prefix('linear_regression_slope_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.linear_regression_slope()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'lrs']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for linear_regression_slope."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['linear_regression_slope'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
