"""Bamboo TA calculations for linear regression slope."""

# -*- coding: utf-8 -*-
# linear_regression_slope.py
import numpy as np
import pandas as pd
from bamboo_ta._rolling import _linear_endpoint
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

    if curve_length < 2:
        lrc = pd.Series(np.nan, index=close.index)
    else:
        lrc = close.rolling(curve_length).apply(_linear_endpoint(curve_length), raw=True)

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

Sources:
    Bamboo TA implementation in bamboo_ta.utility.linear_regression_slope. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(curve_length, slope_length, signal_length) + 1
    lrc = pd.Series(np.nan, index=close.index)
    lrc = close.rolling(curve_length).apply(_linear_endpoint(curve_length), raw=True)
    lrs = lrc.diff()
    slrs = lrs.ewm(span=slope_length, adjust=False).mean()
    alrs = slrs.rolling(window=signal_length).mean()
    uacce = (slrs > alrs) & (slrs > 0)
    dacce = (slrs < alrs) & (slrs < 0)

Availability:
    Leading missing rows on the default reference input: 50
    (lrs, slrs); 62 (alrs); 0 (trend).

Interpretation:
    Read lrs alongside slrs on the same row. The individual fields are described below.

Parameters:
    - close (pandas.Series): Closing prices.
    - curve_length (int): CURVE window in bars. Default is 50.
    - slope_length (int): SLOPE window in bars. Default is 5.
    - signal_length (int): SIGNAL window in bars. Default is 13.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``lrs``, ``slrs``, ``alrs``, ``trend``.

Column meaning + practical usage:
    lrs:
        Calculation in local variables: lrc.diff()
    slrs:
        Calculation in local variables: lrs.ewm(span=slope_length, adjust=False).mean()
    alrs:
        Calculation in local variables: slrs.rolling(window=signal_length).mean()
    trend:
        Trend component. Distinguish the current state from a change of state.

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

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("linear_regression_slope", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for linear_regression_slope."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["linear_regression_slope"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
