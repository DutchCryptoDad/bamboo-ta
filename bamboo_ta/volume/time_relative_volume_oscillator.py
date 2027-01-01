"""Bamboo TA calculations for time relative volume oscillator."""

# -*- coding: utf-8 -*-
# time_relative_volume_oscillator.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def time_relative_volume_oscillator(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    column: str = "close",
    relative_len: int = 6,
    delta_smoothing: int = 9,
    smoothing_line: bool = True,
    show_total_volume: bool = False,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Time Relative Volume Oscillator."""
    min_period = max(200, relative_len + 1, delta_smoothing + 1)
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

    df_copy = pd.DataFrame(
        {
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        }
    )

    price_series = df_copy[column] if column in df_copy.columns else df_copy["close"]

    df_copy.loc[:, "volume_sma_200"] = volume.rolling(200).mean()
    df_copy.loc[:, "total_volume"] = volume.shift(1).rolling(relative_len).sum()
    df_copy.loc[:, "relative_volume"] = volume / (df_copy["total_volume"] / relative_len)

    df_copy.loc[:, "osc"] = 4 / (1 + np.exp(-2 * df_copy["relative_volume"] + 3)) - 0.18
    df_copy.loc[:, "relative_plot"] = df_copy["osc"] * df_copy["volume_sma_200"]

    high_low_range = df_copy["high"] - df_copy["low"]
    df_copy.loc[:, "relative_buy_volume"] = np.where(
        high_low_range == 0,
        0,
        df_copy["relative_plot"] * (price_series - df_copy["low"]) / high_low_range,
    )
    df_copy.loc[:, "relative_sell_volume_pos"] = np.where(
        high_low_range == 0,
        0,
        df_copy["relative_plot"] * (df_copy["high"] - price_series) / high_low_range,
    )

    eps = 1e-10
    vol_sum = df_copy["relative_buy_volume"] + df_copy["relative_sell_volume_pos"] + eps
    df_copy.loc[:, "buy_volume_percent"] = df_copy["relative_buy_volume"] / vol_sum
    df_copy.loc[:, "sell_volume_percent"] = df_copy["relative_sell_volume_pos"] / vol_sum
    df_copy.loc[:, "buy_vs_sell"] = df_copy["buy_volume_percent"] - df_copy["sell_volume_percent"]

    short_ema = (
        df_copy["buy_vs_sell"].ewm(span=21, adjust=False).mean() * df_copy["volume_sma_200"] * 20
    )
    long_ema = (
        df_copy["buy_vs_sell"].ewm(span=36, adjust=False).mean() * df_copy["volume_sma_200"] * 20
    )
    df_copy.loc[:, "buy_vs_sell_diff"] = short_ema - long_ema

    if smoothing_line:
        df_copy.loc[:, "smoothed_delta"] = (
            df_copy["buy_vs_sell_diff"].ewm(span=delta_smoothing, adjust=False).mean()
        )
    else:
        df_copy.loc[:, "smoothed_delta"] = df_copy["buy_vs_sell_diff"]

    df_copy.loc[:, "relative_sell_volume"] = -df_copy["relative_sell_volume_pos"]

    columns_to_return = [
        "relative_buy_volume",
        "relative_sell_volume",
        "buy_vs_sell",
        "smoothed_delta",
    ]
    if show_total_volume:
        columns_to_return.append("total_volume")

    result = finalize_dataframe(
        df_copy[columns_to_return],
        offset=offset,
        fillna=fillna,
    )
    result.index = original_index

    if prefix:
        result = result.rename(columns=lambda c: f"{prefix}_{c}")

    return result


time_relative_volume_oscillator.__doc__ = """
Name:
    Time Relative Volume Oscillator

Description:
    Time Relative Volume Oscillator

Sources:
    Bamboo TA implementation in bamboo_ta.volume.time_relative_volume_oscillator. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(200, relative_len + 1, delta_smoothing + 1)
    high = high.reset_index(drop=True)
    low = low.reset_index(drop=True)
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)
    df_copy.loc[:, 'volume_sma_200'] = volume.rolling(200).mean()
    df_copy.loc[:, 'total_volume'] = volume.shift(1).rolling(relative_len).sum()
    df_copy.loc[:, 'relative_volume'] = volume / (df_copy['total_volume'] / relative_len)

Availability:
    Leading missing rows on the default reference input: 199
    (relative_buy_volume, relative_sell_volume, buy_vs_sell, smoothed_delta).

Interpretation:
    Read relative_buy_volume alongside relative_sell_volume on the same row. The individual
    fields are described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - column (str): Name of the input column. Default is 'close'.
    - relative_len (int): Used in relative_len + 1. Default is 6.
    - delta_smoothing (int): Used in delta_smoothing + 1. Default is 9.
    - smoothing_line (bool): Enable the smoothing line option when true. Default is True.
    - show_total_volume (bool): Enable the show total volume option when true. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``relative_buy_volume``, ``relative_sell_volume``, ``buy_vs_sell``, ``smoothed_delta``.

Column meaning + practical usage:
    relative_buy_volume:
        relative buy volume (Time Relative Volume Oscillator). Access this field with
        result['relative_buy_volume'].
    relative_sell_volume:
        relative sell volume (Time Relative Volume Oscillator). Access this field with
        result['relative_sell_volume'].
    buy_vs_sell:
        buy vs sell (Time Relative Volume Oscillator). Access this field with
        result['buy_vs_sell'].
    smoothed_delta:
        smoothed delta (Time Relative Volume Oscillator). Access this field with
        result['smoothed_delta'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.time_relative_volume_oscillator(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Access an individual output
    result = bta.time_relative_volume_oscillator(df['high'], df['low'], df['close'], df['volume'])
    primary = result['relative_buy_volume']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

    # Method 3: Call through the pandas accessor
    result = df.bta.time_relative_volume_oscillator()

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("time_relative_volume_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for time_relative_volume_oscillator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["time_relative_volume_oscillator"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as err:
        print(f"Error during testing: {err}")


if __name__ == "__main__":
    test()
