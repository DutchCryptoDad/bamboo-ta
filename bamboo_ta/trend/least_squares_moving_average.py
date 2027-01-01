"""Bamboo TA calculations for least squares moving average."""

# -*- coding: utf-8 -*-
# least_squares_moving_average.py
import numpy as np
import pandas as pd
from bamboo_ta._rolling import _linear_endpoint
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)


def least_squares_moving_average(
    close: pd.Series,
    period: int = 21,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Least Squares Moving Average (LSMA)."""
    period = max(int(period), 1)
    close = verify_series(close, period)
    offset = get_offset(offset)

    if close is None:
        return None

    values = close.values
    lsma = np.full(len(close), np.nan)
    endpoint = _linear_endpoint(period)
    for i in range(period - 1, len(values)):
        lsma[i] = endpoint(values[i + 1 - period : i + 1])

    lsma_series = pd.Series(lsma, index=close.index)
    name = "lsma"
    if prefix:
        name = f"{prefix}_{name}"
    lsma_series.name = name

    fill_value = resolve_fillna(fillna)
    lsma_series = apply_offset_and_fill(lsma_series, offset=offset, fillna=fill_value)
    return lsma_series


least_squares_moving_average.__doc__ = """
Name:
    Least Squares Moving Average (LSMA)

Description:
    Fits a line to the most recent `period` bars using least squares regression and
        evaluates that line at the latest point, producing a smooth yet responsive moving
        average.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.least_squares_moving_average. See Description
    and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    endpoint = _linear_endpoint(period)
    lsma[i] = endpoint(values[i + 1 - period:i + 1])
    lsma_series = pd.Series(lsma, index=close.index)
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 20 leading missing rows.

Interpretation:
    Track changes in lsma between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 21.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``lsma``.

Column meaning + practical usage:
    lsma:
        Track changes in lsma between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['lsma'] = bta.least_squares_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.least_squares_moving_average(df['close'])
    df['custom_least_squares_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.least_squares_moving_average(df['close']).rename('least_squares_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.least_squares_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'lsma']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("least_squares_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the least_squares_moving_average indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["least_squares_moving_average"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
