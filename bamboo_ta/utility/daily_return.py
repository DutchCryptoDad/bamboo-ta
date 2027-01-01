"""Bamboo TA calculations for daily return."""

# -*- coding: utf-8 -*-
# daily_return.py
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def daily_return(
    close: pd.Series,
    percent: bool = True,
    scalar: float = 100.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Daily Return."""
    close = verify_series(close, 2)
    offset = get_offset(offset)

    if close is None:
        return None

    result = close.pct_change()
    if percent:
        result = result * scalar

    name = "daily_return"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna, numeric_default=0.0)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


daily_return.__doc__ = """
Name:
    Daily Return

Description:
    Daily Return (also known as simple return) calculates the percentage change in price
        between consecutive periods. It's a fundamental measure that shows how much an
        instrument has gained or lost over a single period, expressed relative to the
        previous price.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.daily_return. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    fill_value = resolve_fillna(fillna, numeric_default=0.0)

Availability:
    Default reference input, before filling or shifting: 1 leading missing rows.

Interpretation:
    Track changes in daily_return between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - percent (bool): Enable the percent option when true. Default is True.
    - scalar (float): Scale factor applied to the calculation. Default is 100.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``daily_return``.

Column meaning + practical usage:
    daily_return:
        Track changes in daily_return between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['daily_return'] = bta.daily_return(df['close'])

    # Method 2: Named result and custom column
    result = bta.daily_return(df['close'])
    df['custom_daily_return'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.daily_return(df['close']).rename('daily_return_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.daily_return()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'daily_return']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("daily_return", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the daily_return indicator.
    """
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["daily_return"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
