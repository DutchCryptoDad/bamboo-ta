"""Bamboo TA calculations for regression slope."""

# -*- coding: utf-8 -*-
# regression_slope.py

import numpy as np
import pandas as pd
from bamboo_ta._rolling import _rolling_reduce
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def regression_slope(
    close: pd.Series,
    lookback_period: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Regression Slope."""
    if lookback_period <= 1:
        raise ValueError("lookback_period must be greater than 1")

    close = verify_series(close, lookback_period)
    offset = get_offset(offset)

    if close is None:
        return None

    x = np.arange(lookback_period, dtype=float)
    x_mean = x.mean()
    denominator = np.sum((x - x_mean) ** 2)

    centered = x - x_mean

    def slopes(rows: np.ndarray) -> np.ndarray:
        delta = rows - rows.mean(axis=1, keepdims=True)
        return (centered * delta).sum(axis=1) / denominator

    result = _rolling_reduce(close, lookback_period, slopes)

    name = "slope"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna, numeric_default=0.0)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


regression_slope.__doc__ = """
Name:
    Regression Slope

Description:
    Computes the slope of the least-squares regression line fitted to the last
        `lookback_period` observations.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.regression_slope. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    x = np.arange(lookback_period, dtype=float)
    x_mean = x.mean()
    denominator = np.sum((x - x_mean) ** 2)
    centered = x - x_mean
    delta = rows - rows.mean(axis=1, keepdims=True)
    fill_value = resolve_fillna(fillna, numeric_default=0.0)

Availability:
    Default reference input, before filling or shifting: 19 leading missing rows.

Interpretation:
    Track changes in slope between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - lookback_period (int): LOOKBACK window in bars. Default is 20.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``slope``.

Column meaning + practical usage:
    slope:
        Track changes in slope between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['slope'] = bta.regression_slope(df['close'])

    # Method 2: Named result and custom column
    result = bta.regression_slope(df['close'])
    df['custom_regression_slope'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.regression_slope(df['close']).rename('regression_slope_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.regression_slope()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'slope']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("regression_slope", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the regression_slope indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["regression_slope"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
