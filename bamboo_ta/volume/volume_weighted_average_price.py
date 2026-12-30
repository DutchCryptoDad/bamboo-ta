"""Bamboo TA calculations for volume weighted average price."""

# -*- coding: utf-8 -*-
# volume_weighted_average_price.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def volume_weighted_average_price(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    window: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Volume Weighted Average Price."""
    min_period = window
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if any(series is None for series in (high, low, close, volume)):
        return None

    original_index = close.index
    high = high.reset_index(drop=True)
    low = low.reset_index(drop=True)
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)

    typical_price = (high + low + close) / 3.0
    typical_price_volume = typical_price * volume

    min_periods = 0 if (isinstance(fillna, bool) and fillna) else window
    total_pv = typical_price_volume.rolling(window, min_periods=min_periods).sum()
    total_volume = volume.rolling(window, min_periods=min_periods).sum()
    vwap = total_pv / total_volume

    name = "vwap"
    if prefix:
        name = f"{prefix}_{name}"
    vwap.name = name
    vwap.index = original_index

    fill_value = resolve_fillna(fillna)
    vwap = apply_offset_and_fill(vwap, offset=offset, fillna=fill_value)
    return vwap


volume_weighted_average_price.__doc__ = """
Name:
    Volume Weighted Average Price

Description:
    Volume Weighted Average Price

Sources:
    Bamboo TA implementation in bamboo_ta.volume.volume_weighted_average_price. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    high = high.reset_index(drop=True)
    low = low.reset_index(drop=True)
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)
    typical_price = (high + low + close) / 3.0
    typical_price_volume = typical_price * volume
    min_periods = 0 if isinstance(fillna, bool) and fillna else window
    total_pv = typical_price_volume.rolling(window, min_periods=min_periods).sum()

Availability:
    Default reference input, before filling or shifting: 13 leading missing rows.

Interpretation:
    Track changes in vwap between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - window (int): Number of observations in the window. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``vwap``.

Column meaning + practical usage:
    vwap:
        Track changes in vwap between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['vwap'] = bta.volume_weighted_average_price(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.volume_weighted_average_price(df['high'], df['low'], df['close'], df['volume'])
    df['custom_volume_weighted_average_price'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.volume_weighted_average_price(df['high'], df['low'], df['close'], df['volume']).rename('volume_weighted_average_price_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'vwap']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.volume_weighted_average_price()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_weighted_average_price", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for volume_weighted_average_price."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["volume_weighted_average_price"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as err:
        print(f"Error during testing: {err}")


if __name__ == "__main__":
    test()
