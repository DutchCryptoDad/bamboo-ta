# -*- coding: utf-8 -*-
# vwap_divergence.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def vwap_divergence(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    open_: pd.Series,
    volume: pd.Series,
    divergence_lookback: int = 5,
    divergence_atr_multiplier: float = 3.0,
    atr_length: int = 14,
    min_bars_between_signals: int = 15,
    gap_threshold_multiplier: float = 1.0,
    anchor: str = "session",
    source: str = "hlc3",
    volume_col: str = "volume",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Vwap Divergence."""
    min_period = max(atr_length, divergence_lookback + 1, 200)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    open_ = verify_series(open_, min_period)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if any(series is None for series in (high, low, close, open_, volume)):
        return None

    original_index = close.index
    high = high.reset_index(drop=True)
    low = low.reset_index(drop=True)
    close = close.reset_index(drop=True)
    open_ = open_.reset_index(drop=True)
    volume = volume.reset_index(drop=True)

    df_copy = pd.DataFrame(
        {
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
            volume_col: volume,
        }
    )

    if source == "hlc3":
        src = (df_copy["high"] + df_copy["low"] + df_copy["close"]) / 3
    elif source == "hl2":
        src = (df_copy["high"] + df_copy["low"]) / 2
    elif source == "ohlc4":
        src = (
            df_copy["open"]
            + df_copy["high"]
            + df_copy["low"]
            + df_copy["close"]
        ) / 4
    elif source == "close":
        src = df_copy["close"]
    else:
        raise ValueError("Invalid source. Use 'hlc3', 'hl2', 'ohlc4', or 'close'")

    def calculate_atr(frame: pd.DataFrame, length: int) -> pd.Series:
        high_low = frame["high"] - frame["low"]
        high_close_prev = (frame["high"] - frame["close"].shift(1)).abs()
        low_close_prev = (frame["low"] - frame["close"].shift(1)).abs()
        true_range = np.maximum(high_low, np.maximum(high_close_prev, low_close_prev))
        return pd.Series(true_range, index=frame.index).rolling(window=length).mean()

    def calculate_vwap(price: pd.Series, vol: pd.Series, frame: pd.DataFrame, anchor_type: str) -> pd.Series:
        if anchor_type == "session":
            if "date" in frame.columns:
                temp = frame.copy()
                temp.loc[:, "date_only"] = pd.to_datetime(temp["date"]).dt.date
            elif isinstance(frame.index, pd.DatetimeIndex):
                temp = frame.copy()
                temp.loc[:, "date_only"] = frame.index.date
            else:
                temp = None

            if temp is not None:
                grouped = []
                for date, group in temp.groupby("date_only"):
                    idx = group.index
                    price_slice = price.loc[idx]
                    vol_slice = vol.loc[idx]
                    vwap_vals = (price_slice * vol_slice).cumsum() / vol_slice.cumsum()
                    grouped.append(vwap_vals)
                if grouped:
                    return pd.concat(grouped).sort_index()

        return (price * vol).cumsum() / vol.cumsum()

    atr = calculate_atr(df_copy, atr_length)
    vwap = calculate_vwap(src, df_copy[volume_col], df_copy, anchor)

    df_copy.loc[:, "vwap"] = vwap
    df_copy.loc[:, "atr"] = atr
    df_copy.loc[:, "vwap_trend"] = np.where(
        vwap > vwap.shift(1), 1, np.where(vwap < vwap.shift(1), -1, 0)
    )
    df_copy.loc[:, "bullish_divergence"] = False
    df_copy.loc[:, "bearish_divergence"] = False

    last_bullish_divergence = -min_bars_between_signals - 1
    last_bearish_divergence = -min_bars_between_signals - 1

    for i in range(divergence_lookback, len(df_copy)):
        current_atr = atr.iloc[i]
        if pd.isna(current_atr) or current_atr == 0:
            continue

        current_close = df_copy["close"].iloc[i]
        prev_close = df_copy["close"].iloc[i - 1]
        current_vwap = vwap.iloc[i]
        prev_vwap = vwap.iloc[i - 1]

        high_current = df_copy["high"].iloc[i]
        low_lookback = df_copy["low"].iloc[i - divergence_lookback]
        last5gain = high_current - low_lookback

        high_lookback = df_copy["high"].iloc[i - divergence_lookback]
        low_current = df_copy["low"].iloc[i]
        last5loss = high_lookback - low_current

        gaps = False
        for j in range(divergence_lookback + 1):
            if i - j > 0:
                open_curr = df_copy["open"].iloc[i - j]
                close_prev = df_copy["close"].iloc[i - j - 1]
                if (
                    abs(open_curr - close_prev)
                    > current_atr * gap_threshold_multiplier
                ):
                    gaps = True
                    break

        high_20 = df_copy["high"].iloc[max(0, i - 19) : i + 1].max()
        low_20 = df_copy["low"].iloc[max(0, i - 19) : i + 1].min()
        range_20 = high_20 - low_20

        bullish_condition = (
            current_close > prev_close
            and current_vwap < prev_vwap
            and last5gain > current_atr * divergence_atr_multiplier
            and not gaps
            and (
                i - last_bullish_divergence > min_bars_between_signals
                or (range_20 > current_atr * 2 and i - last_bullish_divergence > 10)
            )
        )

        if bullish_condition:
            df_copy.at[df_copy.index[i], "bullish_divergence"] = True
            last_bullish_divergence = i

        bearish_condition = (
            current_close < prev_close
            and current_vwap > prev_vwap
            and last5loss > current_atr * divergence_atr_multiplier
            and not gaps
            and (
                i - last_bearish_divergence > min_bars_between_signals
                or (range_20 > current_atr * 2 and i - last_bearish_divergence > 10)
            )
        )

        if bearish_condition:
            df_copy.at[df_copy.index[i], "bearish_divergence"] = True
            last_bearish_divergence = i

    result = finalize_dataframe(
        df_copy[["vwap", "atr", "vwap_trend", "bullish_divergence", "bearish_divergence"]],
        offset=offset,
        fillna=fillna,
    )
    result.index = original_index

    if prefix:
        result = result.rename(columns=lambda c: f"{prefix}_{c}")

    return result


vwap_divergence.__doc__ = """
Name:
    VWAP Divergence

Description:
    Calculates cumulative volume-weighted average price, a rolling-SMA ATR,
    VWAP direction, and filtered bullish/bearish divergence events. A bullish
    event requires price to rise while VWAP falls; a bearish event requires the
    inverse, with ATR, gap, range, and signal-spacing filters.

Parameters:
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - close (pd.Series): Closing prices.
    - open_ (pd.Series): Opening prices.
    - volume (pd.Series): Traded volume.
    - divergence_lookback (int): Price-move comparison window. Default is 5.
    - divergence_atr_multiplier (float): Required move in ATR units. Default is 3.0.
    - atr_length (int): Rolling ATR length. Default is 14.
    - min_bars_between_signals (int): Minimum signal spacing. Default is 15.
    - gap_threshold_multiplier (float): Gap rejection threshold in ATR units. Default is 1.0.
    - anchor (str): VWAP anchoring mode. Default is ``session``.
    - source (str): One of ``hlc3``, ``hl2``, ``ohlc4``, or ``close``.
    - volume_col (str): Internal volume column name. Default is ``volume``.
    - offset (int): Number of rows to shift all outputs. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive.
    - prefix (str): Optional prefix applied to every output column.

Returns:
    pd.DataFrame: Columns ``vwap``, ``atr``, ``vwap_trend``,
    ``bullish_divergence``, and ``bearish_divergence`` (prefixed when requested).

Examples:
    import bamboo_ta as bta
    columns = ['vwap', 'atr', 'vwap_trend', 'bullish_divergence', 'bearish_divergence']

    # Method 1: Return the standalone analysis table
    result = bta.vwap_divergence(
        df['high'], df['low'], df['close'], df['open'], df['volume']
    )

    # Method 2: Access an individual output
    result = bta.vwap_divergence(
        df['high'], df['low'], df['close'], df['open'], df['volume']
    )
    primary = result['vwap']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    Repository-specific divergence algorithm; formulas and filters are documented in this module.
"""

def test():
    """Test function for vwap_divergence."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['vwap_divergence'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as err:
        print(f"Error during testing: {err}")


if __name__ == "__main__":
    test()
