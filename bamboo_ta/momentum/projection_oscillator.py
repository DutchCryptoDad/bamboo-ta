"""Bamboo TA calculations for projection oscillator."""

# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
from bamboo_ta.utils import get_offset, verify_series, resolve_fillna, apply_offset_and_fill
from bamboo_ta.trend.least_squares_moving_average import least_squares_moving_average


def projection_oscillator(
    close: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Projection Oscillator (PO)."""
    length = int(length) if length and length > 0 else 14
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    # Linear regression is functionally equivalent to Least Squares Moving Average
    lr = least_squares_moving_average(close, period=length)

    # po = 100 * (close - lr) / lr
    po = 100 * (close - lr) / lr.replace(0, np.nan)

    po.name = f"{prefix}PO_{length}"

    fill_value = resolve_fillna(fillna)
    return apply_offset_and_fill(po, offset=offset, fillna=fill_value)


projection_oscillator.__doc__ = """
Name:
    Projection Oscillator (PO)

Description:
    The Projection Oscillator measures the percentage deviation of price
            from its linear regression trend line. It helps identify overbought
            and oversold conditions relative to the trend.

            Technical Analysis of Stock Trends by Edwards & Magee

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.projection_oscillator. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    lr = least_squares_moving_average(close, period=length)
    po = 100 * (close - lr) / lr.replace(0, np.nan)
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 13 leading missing rows.

Interpretation:
    Track changes in PO_14 between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``PO_14``.

Column meaning + practical usage:
    PO_14:
        Track changes in PO_14 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['PO_14'] = bta.projection_oscillator(df['close'])

    # Method 2: Named result and custom column
    result = bta.projection_oscillator(df['close'])
    df['custom_projection_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.projection_oscillator(df['close']).rename('projection_oscillator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.projection_oscillator()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'PO_14']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("projection_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the projection_oscillator indicator.
    """
    from bamboo_ta import test_indicator

    test_indicator(globals()["projection_oscillator"])


if __name__ == "__main__":
    test()
