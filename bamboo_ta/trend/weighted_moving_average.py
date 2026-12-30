"""Bamboo TA calculations for weighted moving average."""

# -*- coding: utf-8 -*-
# weighted_moving_average.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def weighted_moving_average(
    close: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Weighted Moving Average."""
    if length <= 0:
        raise ValueError("length must be greater than 0")

    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    weights = np.arange(1, length + 1, dtype=float)

    def _calc(window: np.ndarray) -> float:
        return float(np.dot(window, weights) / weights.sum())

    result = close.rolling(window=length).apply(_calc, raw=True)

    name = "wma"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


weighted_moving_average.__doc__ = """
Name:
    Weighted Moving Average

Description:
    Weighted Moving Average (WMA)

Sources:
    Bamboo TA implementation in bamboo_ta.trend.weighted_moving_average. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    weights = np.arange(1, length + 1, dtype=float)
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 9 leading missing rows.

Interpretation:
    Track changes in wma between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``wma``.

Column meaning + practical usage:
    wma:
        Track changes in wma between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['wma'] = bta.weighted_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.weighted_moving_average(df['close'])
    df['custom_weighted_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.weighted_moving_average(df['close']).rename('weighted_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.weighted_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'wma']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("weighted_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the weighted_moving_average indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["weighted_moving_average"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
