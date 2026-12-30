"""Bamboo TA calculations for volume weighted average price bands."""

# -*- coding: utf-8 -*-
# volume_weighted_average_price_bands.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def volume_weighted_average_price_bands(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    window_size: int = 20,
    num_of_std: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Volume Weighted Average Price Bands."""
    min_period = window_size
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

    typical_price = (close + high + low) / 3
    cum_typical_volume = (typical_price * volume).cumsum()
    cum_volume = volume.cumsum()
    vwap = cum_typical_volume / cum_volume
    rolling_std = vwap.rolling(window=window_size).std()

    vwap_low = vwap - (rolling_std * num_of_std)
    vwap_high = vwap + (rolling_std * num_of_std)

    columns = {
        "vwap_low": vwap_low,
        "vwap": vwap,
        "vwap_high": vwap_high,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )
    result.index = original_index

    return result


volume_weighted_average_price_bands.__doc__ = """
Name:
    Volume Weighted Average Price Bands

Description:
    Calculates cumulative HLC3 VWAP and places bands around it using the rolling
    standard deviation of the VWAP series. ``window_size`` controls only the
    standard-deviation window; the center line remains cumulative from the first row.

Sources:
    Bamboo TA implementation in bamboo_ta.volume.volume_weighted_average_price_bands. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    high = high.reset_index(drop=True)
    low = low.reset_index(drop=True)
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)
    typical_price = (close + high + low) / 3
    cum_typical_volume = (typical_price * volume).cumsum()
    cum_volume = volume.cumsum()
    vwap = cum_typical_volume / cum_volume

Availability:
    Leading missing rows on the default reference input: 19
    (vwap_low, vwap_high); 0 (vwap).

Interpretation:
    Read vwap_low alongside vwap on the same row. The individual fields are described below.

Parameters:
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - close (pd.Series): Closing prices.
    - volume (pd.Series): Traded volume.
    - window_size (int): VWAP standard-deviation window. Default is 20.
    - num_of_std (float): Band-width multiplier. Default is 1.0.
    - offset (int): Number of rows to shift all outputs. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive.
    - prefix (str): Optional prefix applied to every output column.

Returns:
    pd.DataFrame: Columns ``vwap_low``, ``vwap``, and ``vwap_high``
    (prefixed when requested).

Column meaning + practical usage:
    vwap_low:
        Calculation in local variables: vwap - rolling_std * num_of_std
    vwap:
        Calculation in local variables: cum_typical_volume / cum_volume
    vwap_high:
        Calculation in local variables: vwap + rolling_std * num_of_std

Examples:
    import bamboo_ta as bta

    # Method 1: Return the standalone analysis table
    result = bta.volume_weighted_average_price_bands(
        df['high'], df['low'], df['close'], df['volume'], window_size=20
    )

    # Method 2: Access an individual output
    result = bta.volume_weighted_average_price_bands(
        df['high'], df['low'], df['close'], df['volume'], window_size=20
    )
    primary = result['vwap_low']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

    # Method 3: Call through the pandas accessor
    result = df.bta.volume_weighted_average_price_bands()

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_weighted_average_price_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific cumulative VWAP band implementation.
"""


def test():
    """Test function for volume_weighted_average_price_bands."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["volume_weighted_average_price_bands"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as err:
        print(f"Error during testing: {err}")


if __name__ == "__main__":
    test()
