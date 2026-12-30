"""Bamboo TA calculations for ultimate oscillator."""

# -*- coding: utf-8 -*-
# ultimate_oscillator.py (refactored)

import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def ultimate_oscillator(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    window1: int = 7,
    window2: int = 14,
    window3: int = 28,
    weight1: float = 4.0,
    weight2: float = 2.0,
    weight3: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = False,
    prefix: str = "",
) -> pd.Series:
    """Ultimate Oscillator."""
    min_period = max(window1, window2, window3) + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    close_shift = close.shift(1)
    true_range = np.maximum(high, close_shift) - np.minimum(low, close_shift)
    buying_pressure = close - np.minimum(low, close_shift)

    min_periods_s = window1
    min_periods_m = window2
    min_periods_l = window3

    avg_s = (
        buying_pressure.rolling(window1, min_periods=min_periods_s).sum()
        / true_range.rolling(window1, min_periods=min_periods_s).sum()
    )
    avg_m = (
        buying_pressure.rolling(window2, min_periods=min_periods_m).sum()
        / true_range.rolling(window2, min_periods=min_periods_m).sum()
    )
    avg_l = (
        buying_pressure.rolling(window3, min_periods=min_periods_l).sum()
        / true_range.rolling(window3, min_periods=min_periods_l).sum()
    )

    uo = (
        100.0
        * ((weight1 * avg_s) + (weight2 * avg_m) + (weight3 * avg_l))
        / (weight1 + weight2 + weight3)
    )

    name = f"UO_{window1}_{window2}_{window3}"
    if prefix:
        name = f"{prefix}_{name}"
    uo.name = name

    fill_value = resolve_fillna(fillna, numeric_default=50.0)
    uo = apply_offset_and_fill(uo, offset=offset, fillna=fill_value)
    return uo


ultimate_oscillator.__doc__ = """
Name:
    Ultimate Oscillator

Description:
    Ultimate Oscillator

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.ultimate_oscillator. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(window1, window2, window3) + 1
    close_shift = close.shift(1)
    true_range = np.maximum(high, close_shift) - np.minimum(low, close_shift)
    buying_pressure = close - np.minimum(low, close_shift)
    avg_s = buying_pressure.rolling(window1, min_periods=min_periods_s).sum() / true_range.rolling(window1, min_periods=min_periods_s).sum()
    avg_m = buying_pressure.rolling(window2, min_periods=min_periods_m).sum() / true_range.rolling(window2, min_periods=min_periods_m).sum()
    avg_l = buying_pressure.rolling(window3, min_periods=min_periods_l).sum() / true_range.rolling(window3, min_periods=min_periods_l).sum()
    uo = 100.0 * (weight1 * avg_s + weight2 * avg_m + weight3 * avg_l) / (weight1 + weight2 + weight3)

Availability:
    Default reference input, before filling or shifting: 28 leading missing rows.

Interpretation:
    Track changes in UO_7_14_28 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - window1 (int): Used in max(window1, window2, window3). Default is 7.
    - window2 (int): Used in max(window1, window2, window3). Default is 14.
    - window3 (int): Used in max(window1, window2, window3). Default is 28.
    - weight1 (float): Used in weight1 * avg_s. Default is 4.0.
    - weight2 (float): Used in weight2 * avg_m. Default is 2.0.
    - weight3 (float): Used in weight3 * avg_l. Default is 1.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is False.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``UO_7_14_28``.

Column meaning + practical usage:
    UO_7_14_28:
        Track changes in UO_7_14_28 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['UO_7_14_28'] = bta.ultimate_oscillator(df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.ultimate_oscillator(df['high'], df['low'], df['close'])
    df['custom_ultimate_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.ultimate_oscillator(df['high'], df['low'], df['close']).rename('ultimate_oscillator_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'UO_7_14_28']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.ultimate_oscillator()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ultimate_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the ultimate_oscillator indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["ultimate_oscillator"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
