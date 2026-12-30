"""Bamboo TA calculations for hull moving average."""

# -*- coding: utf-8 -*-
# hull_moving_average.py
import math
import pandas as pd
from bamboo_ta._rolling import _rolling_wma
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def hull_moving_average(
    close: pd.Series,
    period: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Hull Moving Average (HMA)."""
    if period <= 0:
        raise ValueError("period must be greater than 0")

    close = verify_series(close, period)
    offset = get_offset(offset)

    if close is None:
        return None

    half_length = max(1, math.floor(period / 2))
    sqrt_length = max(1, math.floor(math.sqrt(period)))

    wma_half = _rolling_wma(close, length=half_length)
    wma_full = _rolling_wma(close, length=period)

    h = 2 * wma_half - wma_full
    h.name = "h"

    hma = _rolling_wma(h, length=sqrt_length)
    hma.name = "hma"

    if prefix:
        hma.name = f"{prefix}_{hma.name}"

    fill_value = resolve_fillna(fillna)
    hma = apply_offset_and_fill(hma, offset=offset, fillna=fill_value)
    return hma


hull_moving_average.__doc__ = """
Name:
    Hull Moving Average (HMA)

Description:
    David Hull's moving average reduces lag while maintaining smoothness by combining
        weighted moving averages of different lengths (period/2, period) and then smoothing
        the result with a weighted MA of sqrt(period).

Sources:
    Bamboo TA implementation in bamboo_ta.trend.hull_moving_average. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    half_length = max(1, math.floor(period / 2))
    sqrt_length = max(1, math.floor(math.sqrt(period)))
    wma_half = _rolling_wma(close, length=half_length)
    wma_full = _rolling_wma(close, length=period)
    h = 2 * wma_half - wma_full
    hma = _rolling_wma(h, length=sqrt_length)
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 10 leading missing rows.

Interpretation:
    Track changes in hma between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``hma``.

Column meaning + practical usage:
    hma:
        Track changes in hma between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['hma'] = bta.hull_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.hull_moving_average(df['close'])
    df['custom_hull_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.hull_moving_average(df['close']).rename('hull_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.hull_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'hma']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hull_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the hull_moving_average indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["hull_moving_average"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
