"""Bamboo TA calculations for price volume trend."""

# -*- coding: utf-8 -*-
# price_volume_trend.py (refactored)

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def price_volume_trend(
    close: pd.Series,
    volume: pd.Series,
    fillna: bool = False,
    smoothing_factor: int | None = None,
    signal_type: str = "SMA",
    signal_length: int = 21,
    dropnans: bool = False,
    offset: int = 0,
    prefix: str = "",
) -> pd.DataFrame:
    """Price Volume Trend."""
    min_period = signal_length + 1
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if close is None or volume is None:
        return None

    original_index = close.index
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)

    pct_change = close.pct_change().fillna(0)
    pvt = (pct_change * volume).cumsum()

    if smoothing_factor:
        min_periods = 0 if fillna else smoothing_factor
        pvt = pvt.rolling(smoothing_factor, min_periods=min_periods).mean()

    signal_type_u = signal_type.upper()
    if signal_type_u == "SMA":
        pvt_signal = pvt.rolling(
            window=signal_length, min_periods=1 if fillna else signal_length
        ).mean()
    elif signal_type_u == "EMA":
        pvt_signal = pvt.ewm(
            span=signal_length, adjust=False, min_periods=1 if fillna else signal_length
        ).mean()
    else:
        raise ValueError("signal_type must be either 'SMA' or 'EMA'")

    columns = {
        "price_volume_trend": pvt,
        "signal": pvt_signal,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )
    result.index = original_index

    if dropnans:
        result = result.dropna()

    return result


price_volume_trend.__doc__ = """
Name:
    Price Volume Trend

Description:
    Price Volume Trend

Sources:
    Bamboo TA implementation in bamboo_ta.volume.price_volume_trend. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = signal_length + 1
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)
    pct_change = close.pct_change().fillna(0)
    pvt = (pct_change * volume).cumsum()
    pvt = pvt.rolling(smoothing_factor, min_periods=min_periods).mean()
    signal_type_u = signal_type.upper()
    pvt_signal = pvt.rolling(window=signal_length, min_periods=1 if fillna else signal_length).mean()

Availability:
    Leading missing rows on the default reference input: 0
    (price_volume_trend); 20 (signal).

Interpretation:
    Read price_volume_trend alongside signal on the same row. The individual fields are
    described below.

Parameters:
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - fillna (bool): Optional missing-value fill directive. Default is False.
    - smoothing_factor (int | None): Used in pvt.rolling(smoothing_factor, min_periods=min_periods). Default is None.
    - signal_type (str): Used in signal_type.upper(). Default is 'SMA'.
    - signal_length (int): SIGNAL window in bars. Default is 21.
    - dropnans (bool): Enable the dropnans option when true. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``price_volume_trend``, ``signal``.

Column meaning + practical usage:
    price_volume_trend:
        price volume trend (Price Volume Trend). Access this field with
        result['price_volume_trend'].
    signal:
        signal (Price Volume Trend). Access this field with result['signal'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.price_volume_trend(df['close'], df['volume'])

    # Method 2: Access an individual output
    result = bta.price_volume_trend(df['close'], df['volume'])
    primary = result['price_volume_trend']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

    # Method 3: Call through the pandas accessor
    result = df.bta.price_volume_trend()

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("price_volume_trend", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for price_volume_trend."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["price_volume_trend"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as err:
        print(f"Error during testing: {err}")


if __name__ == "__main__":
    test()
