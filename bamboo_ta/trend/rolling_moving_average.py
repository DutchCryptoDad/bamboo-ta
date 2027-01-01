"""Bamboo TA calculations for rolling moving average."""

# -*- coding: utf-8 -*-
# rolling_moving_average.py
import pandas as pd
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)


def rolling_moving_average(
    close: pd.Series,
    period: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Rolling Moving Average (RMA)."""
    period = max(int(period), 1)
    close = verify_series(close, period)
    offset = get_offset(offset)

    if close is None:
        return None

    rma = close.ewm(alpha=1 / period, adjust=False).mean()

    name = "rma"
    if prefix:
        name = f"{prefix}_{name}"
    rma.name = name

    fill_value = resolve_fillna(fillna)
    rma = apply_offset_and_fill(rma, offset=offset, fillna=fill_value)
    return rma


rolling_moving_average.__doc__ = """
Name:
    Rolling Moving Average (RMA)

Description:
    EMA-style moving average using alpha=1/period (a.k.a. Wilder's smoothing).

Sources:
    Bamboo TA implementation in bamboo_ta.trend.rolling_moving_average. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    rma = close.ewm(alpha=1 / period, adjust=False).mean()
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in rma between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``rma``.

Column meaning + practical usage:
    rma:
        Track changes in rma between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['rma'] = bta.rolling_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.rolling_moving_average(df['close'])
    df['custom_rolling_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.rolling_moving_average(df['close']).rename('rolling_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.rolling_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'rma']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rolling_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the rolling_moving_average indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["rolling_moving_average"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
