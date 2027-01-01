"""Bamboo TA calculations for mean absolute deviation."""

# -*- coding: utf-8 -*-
# mean_absolute_deviation.py
import numpy as np
import pandas as pd
from bamboo_ta._rolling import _rolling_mad
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def mean_absolute_deviation(
    close: pd.Series,
    length: int = 30,
    min_periods: int | None = None,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Mean Absolute Deviation."""
    length = int(length) if length and length > 0 else 30
    min_periods = int(min_periods) if min_periods and min_periods > 0 else length

    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    if min_periods == length:
        result = _rolling_mad(close, length)
    else:
        result = close.rolling(length, min_periods=min_periods).apply(
            lambda values: np.abs(values - values.mean()).mean(), raw=True
        )

    name = "mad"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna, numeric_default=0.0)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


mean_absolute_deviation.__doc__ = """
Name:
    Mean Absolute Deviation

Description:
    Computes the rolling mean absolute deviation, a robust measure of dispersion.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.mean_absolute_deviation. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_periods = int(min_periods) if min_periods and min_periods > 0 else length
    fill_value = resolve_fillna(fillna, numeric_default=0.0)

Availability:
    Default reference input, before filling or shifting: 29 leading missing rows.

Interpretation:
    Track changes in mad between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - min_periods (int | None): Minimum observations required for a valid window. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``mad``.

Column meaning + practical usage:
    mad:
        Track changes in mad between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['mad'] = bta.mean_absolute_deviation(df['close'])

    # Method 2: Named result and custom column
    result = bta.mean_absolute_deviation(df['close'])
    df['custom_mean_absolute_deviation'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.mean_absolute_deviation(df['close']).rename('mean_absolute_deviation_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.mean_absolute_deviation()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'mad']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("mean_absolute_deviation", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for mean_absolute_deviation."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["mean_absolute_deviation"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
