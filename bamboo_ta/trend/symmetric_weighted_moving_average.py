"""Bamboo TA calculations for symmetric weighted moving average."""

# -*- coding: utf-8 -*-
import numpy as np
import pandas as pd
from bamboo_ta.utils import get_offset, verify_series, resolve_fillna, apply_offset_and_fill
from bamboo_ta.utility.symmetric_triangle import symmetric_triangle


def symmetric_weighted_moving_average(
    close: pd.Series,
    length: int = 10,
    asc: bool = True,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Symmetric Weighted Moving Average (SWMA)."""
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    # Get triangle weights
    triangle_df = symmetric_triangle(n=length, weighted=True)

    # Check if the result is a DataFrame (from the utility function's shape)
    if isinstance(triangle_df, pd.DataFrame):
        w = triangle_df["symtri_weights"].values
    else:
        # In case it returns an array
        w = np.array(triangle_df)

    if not asc:
        w = w[::-1]

    # Normalize weights just to ensure they sum to 1
    w = w / np.sum(w)

    def _compute(x):
        return np.dot(w, x)

    swma = close.rolling(length).apply(_compute, raw=True)

    swma.name = f"{prefix}SWMA_{length}"

    fill_value = resolve_fillna(fillna)
    return apply_offset_and_fill(swma, offset=offset, fillna=fill_value)


symmetric_weighted_moving_average.__doc__ = """
Name:
    Symmetric Weighted Moving Average (SWMA)

Description:
    Symmetric Weighted Moving Average where weights are based on a
        symmetric triangle.
        For example: n=3 -> [1, 2, 1], n=4 -> [1, 2, 2, 1], etc.
        This moving average has a variable length in contrast to TradingView's
        fixed length of 4.

        https://www.tradingview.com/study-script-reference/#fun_swma

Sources:
    Bamboo TA implementation in bamboo_ta.trend.symmetric_weighted_moving_average. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    triangle_df = symmetric_triangle(n=length, weighted=True)
    w = np.array(triangle_df)
    w = w / np.sum(w)
    swma = close.rolling(length).apply(_compute, raw=True)
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 9 leading missing rows.

Interpretation:
    Track changes in SWMA_10 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - asc (bool): Enable the asc option when true. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``SWMA_10``.

Column meaning + practical usage:
    SWMA_10:
        Track changes in SWMA_10 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['SWMA_10'] = bta.symmetric_weighted_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.symmetric_weighted_moving_average(df['close'])
    df['custom_symmetric_weighted_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.symmetric_weighted_moving_average(df['close']).rename('symmetric_weighted_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.symmetric_weighted_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'SWMA_10']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("symmetric_weighted_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.tradingview.com/study-script-reference/#fun_swma
"""


def test():
    """
    Test function for the symmetric_weighted_moving_average indicator.
    """
    from bamboo_ta import test_indicator

    test_indicator(globals()["symmetric_weighted_moving_average"])


if __name__ == "__main__":
    test()
