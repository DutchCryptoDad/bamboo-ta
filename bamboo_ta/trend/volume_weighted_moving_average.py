"""Bamboo TA calculations for volume weighted moving average."""

# -*- coding: utf-8 -*-
# volume_weighted_moving_average.py
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def volume_weighted_moving_average(
    close: pd.Series,
    volume: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Volume Weighted Moving Average."""
    if length <= 0:
        raise ValueError("length must be greater than 0")

    close = verify_series(close, length)
    volume = verify_series(volume, length)
    offset = get_offset(offset)

    if close is None or volume is None:
        return None

    pv = close * volume
    vwma = pv.rolling(window=length).sum() / volume.rolling(window=length).sum()

    name = "vwma"
    if prefix:
        name = f"{prefix}_{name}"
    vwma.name = name

    fill_value = resolve_fillna(fillna)
    vwma = apply_offset_and_fill(vwma, offset=offset, fillna=fill_value)
    return vwma


volume_weighted_moving_average.__doc__ = """
Name:
    Volume Weighted Moving Average

Description:
    Volume Weighted Moving Average (VWMA)

Sources:
    Bamboo TA implementation in bamboo_ta.trend.volume_weighted_moving_average. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    pv = close * volume
    vwma = pv.rolling(window=length).sum() / volume.rolling(window=length).sum()
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 9 leading missing rows.

Interpretation:
    Track changes in vwma between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``vwma``.

Column meaning + practical usage:
    vwma:
        Track changes in vwma between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['vwma'] = bta.volume_weighted_moving_average(df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.volume_weighted_moving_average(df['close'], df['volume'])
    df['custom_volume_weighted_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.volume_weighted_moving_average(df['close'], df['volume']).rename('volume_weighted_moving_average_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'vwma']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.volume_weighted_moving_average()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_weighted_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the volume_weighted_moving_average indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["volume_weighted_moving_average"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
