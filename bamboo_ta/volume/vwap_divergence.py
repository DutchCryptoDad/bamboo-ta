"""Bamboo TA calculations for vwap divergence."""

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
        src = (df_copy["open"] + df_copy["high"] + df_copy["low"] + df_copy["close"]) / 4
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

    def calculate_vwap(
        price: pd.Series, vol: pd.Series, frame: pd.DataFrame, anchor_type: str
    ) -> pd.Series:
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
    # All gaps in a window are compared to the ATR of the current bar.
    previous_close = close.shift(1)
    previous_vwap = vwap.shift(1)
    max_gap = (open_ - previous_close).abs().rolling(divergence_lookback + 1, min_periods=1).max()
    eligible = atr.notna() & (atr != 0) & ~(max_gap > atr * gap_threshold_multiplier)
    threshold = atr * divergence_atr_multiplier
    bullish = (
        eligible
        & (close > previous_close)
        & (vwap < previous_vwap)
        & ((high - low.shift(divergence_lookback)) > threshold)
    )
    bearish = (
        eligible
        & (close < previous_close)
        & (vwap > previous_vwap)
        & ((high.shift(divergence_lookback) - low) > threshold)
    )
    span = high.rolling(20, min_periods=1).max() - low.rolling(20, min_periods=1).min()
    wide = (span > atr * 2).to_numpy()

    def spaced_signals(candidates: pd.Series) -> np.ndarray:
        # Only accepted signals reset the cooldown, independently per side.
        signals = np.zeros(len(candidates), dtype=bool)
        last = -min_bars_between_signals - 1
        for i in np.flatnonzero(candidates):
            elapsed = i - last
            if elapsed > min_bars_between_signals or (wide[i] and elapsed > 10):
                signals[i] = True
                last = i
        return signals

    df_copy["bullish_divergence"] = spaced_signals(bullish)
    df_copy["bearish_divergence"] = spaced_signals(bearish)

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

Sources:
    Bamboo TA implementation in bamboo_ta.volume.vwap_divergence. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(atr_length, divergence_lookback + 1, 200)
    high = high.reset_index(drop=True)
    low = low.reset_index(drop=True)
    close = close.reset_index(drop=True)
    open_ = open_.reset_index(drop=True)
    volume = volume.reset_index(drop=True)
    src = (df_copy['high'] + df_copy['low'] + df_copy['close']) / 3
    src = (df_copy['high'] + df_copy['low']) / 2

Availability:
    Leading missing rows on the default reference input: 0
    (vwap, vwap_trend, bullish_divergence, bearish_divergence); 14 (atr).

Interpretation:
    Read vwap alongside atr on the same row. The individual fields are described below.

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

Column meaning + practical usage:
    vwap:
        Calculation in local variables: calculate_vwap(src, df_copy[volume_col], df_copy, anchor)
    atr:
        Average true range in price units. Use it as a volatility scale.
    vwap_trend:
        vwap trend (VWAP Divergence). Access this field with result['vwap_trend'].
    bullish_divergence:
        bullish divergence (VWAP Divergence). Access this field with
        result['bullish_divergence'].
    bearish_divergence:
        bearish divergence (VWAP Divergence). Access this field with
        result['bearish_divergence'].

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

    # Method 3: Call through the pandas accessor
    result = df.bta.vwap_divergence()

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("vwap_divergence", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific divergence algorithm; formulas and filters are documented in this module.
"""


def test():
    """Test function for vwap_divergence."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["vwap_divergence"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as err:
        print(f"Error during testing: {err}")


if __name__ == "__main__":
    test()
