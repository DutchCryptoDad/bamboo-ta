"""Bamboo TA calculations for median."""

# -*- coding: utf-8 -*-
# median.py
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def median(
    close: pd.Series,
    length: int = 30,
    min_periods: int | None = None,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Rolling Median."""
    length = int(length) if length and length > 0 else 30
    min_periods = int(min_periods) if min_periods and min_periods > 0 else length

    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    result = close.rolling(window=length, min_periods=min_periods).median()

    name = "median"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna, numeric_default=0.0)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


median.__doc__ = """
Name:
    Rolling Median

Description:
    Calculates the rolling median, which is less sensitive to outliers than the mean.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.median. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_periods = int(min_periods) if min_periods and min_periods > 0 else length
    fill_value = resolve_fillna(fillna, numeric_default=0.0)

Availability:
    Default reference input, before filling or shifting: 29 leading missing rows.

Interpretation:
    Track changes in median between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - min_periods (int | None): Minimum observations required for a valid window. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``median``.

Column meaning + practical usage:
    median:
        Track changes in median between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['median'] = bta.median(df['close'])

    # Method 2: Named result and custom column
    result = bta.median(df['close'])
    df['custom_median'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.median(df['close']).rename('median_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.median()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'median']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("median", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the median indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["median"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
