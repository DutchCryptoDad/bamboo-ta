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
        df_copy["relative_plot"]
        * (price_series - df_copy["low"])
        / high_low_range,
    )
    df_copy.loc[:, "relative_sell_volume_pos"] = np.where(
        high_low_range == 0,
        0,
        df_copy["relative_plot"]
        * (df_copy["high"] - price_series)
        / high_low_range,
    )

    eps = 1e-10
    vol_sum = (
        df_copy["relative_buy_volume"] + df_copy["relative_sell_volume_pos"] + eps
    )
    df_copy.loc[:, "buy_volume_percent"] = df_copy["relative_buy_volume"] / vol_sum
    df_copy.loc[:, "sell_volume_percent"] = df_copy["relative_sell_volume_pos"] / vol_sum
    df_copy.loc[:, "buy_vs_sell"] = (
        df_copy["buy_volume_percent"] - df_copy["sell_volume_percent"]
    )

    short_ema = (
        df_copy["buy_vs_sell"].ewm(span=21, adjust=False).mean()
        * df_copy["volume_sma_200"]
        * 20
    )
    long_ema = (
        df_copy["buy_vs_sell"].ewm(span=36, adjust=False).mean()
        * df_copy["volume_sma_200"]
        * 20
    )
    df_copy.loc[:, "buy_vs_sell_diff"] = short_ema - long_ema

    if smoothing_line:
        df_copy.loc[:, "smoothed_delta"] = df_copy["buy_vs_sell_diff"].ewm(
            span=delta_smoothing, adjust=False
        ).mean()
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

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - column (str): Controls the column calculation. Default is 'close'.
    - relative_len (int): Controls the relative len calculation. Default is 6.
    - delta_smoothing (int): Controls the delta smoothing calculation. Default is 9.
    - smoothing_line (bool): Controls the smoothing line calculation. Default is True.
    - show_total_volume (bool): Controls the show total volume calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``relative_buy_volume``, ``relative_sell_volume``, ``buy_vs_sell``, ``smoothed_delta``.

Column meaning + practical usage:
    relative_buy_volume:
        Output component; interpret its level or state using the Description and Formula above.
    relative_sell_volume:
        Output component; interpret its level or state using the Description and Formula above.
    buy_vs_sell:
        Output component; interpret its level or state using the Description and Formula above.
    smoothed_delta:
        Output component; interpret its level or state using the Description and Formula above.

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

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for time_relative_volume_oscillator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['time_relative_volume_oscillator'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as err:
        print(f"Error during testing: {err}")


if __name__ == "__main__":
    test()
