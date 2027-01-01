"""Bamboo TA calculations for pivot point supertrend."""

# -*- coding: utf-8 -*-
# pivot_point_supertrend.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def pivot_point_supertrend(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    prd: int = 2,
    factor: float = 3.0,
    atr_period: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Pivot Point SuperTrend."""
    prd = max(int(prd), 1)
    atr_period = max(int(atr_period), 1)
    factor = float(factor)
    offset = get_offset(offset)

    high = verify_series(high, prd + atr_period + 2)
    low = verify_series(low, prd + atr_period + 2)
    close = verify_series(close, prd + atr_period + 2)

    if high is None or low is None or close is None:
        return None

    df = pd.DataFrame({"high": high, "low": low, "close": close})
    n = len(df)
    high_vals = df["high"].to_numpy()
    low_vals = df["low"].to_numpy()

    pivot_highs = np.full(n, np.nan)
    pivot_lows = np.full(n, np.nan)

    for i in range(n):
        if i >= prd and i < n - prd:
            curr_high = high_vals[i]
            if all(high_vals[i - j] < curr_high for j in range(1, prd + 1)) and all(
                high_vals[i + j] < curr_high for j in range(1, prd + 1)
            ):
                idx = i + prd
                if idx < n:
                    pivot_highs[idx] = round(curr_high, 9)

            curr_low = low_vals[i]
            if all(low_vals[i - j] > curr_low for j in range(1, prd + 1)) and all(
                low_vals[i + j] > curr_low for j in range(1, prd + 1)
            ):
                idx = i + prd
                if idx < n:
                    pivot_lows[idx] = round(curr_low, 9)

    support = pd.Series(pivot_lows, index=df.index).ffill()
    resistance = pd.Series(pivot_highs, index=df.index).ffill()

    center = np.full(n, np.nan)
    for i in range(n):
        lastpp = (
            pivot_highs[i]
            if not np.isnan(pivot_highs[i])
            else pivot_lows[i]
            if not np.isnan(pivot_lows[i])
            else np.nan
        )
        if not np.isnan(lastpp):
            if i == 0 or np.isnan(center[i - 1]):
                center[i] = round(lastpp, 9)
            else:
                center[i] = round((center[i - 1] * 2 + lastpp) / 3, 9)
        else:
            if i > 0:
                center[i] = center[i - 1]

    center_series = pd.Series(center, index=df.index)

    high_low = df["high"] - df["low"]
    high_close = (df["high"] - df["close"].shift()).abs()
    low_close = (df["low"] - df["close"].shift()).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)

    # Keep the original ATR seed, recurrence and per-bar rounding.
    ranges = true_range.to_numpy()
    atr = np.empty(n, dtype=float)
    atr[0] = ranges[0]
    for i in range(1, n):
        atr[i] = round((ranges[i] + (atr_period - 1) * atr[i - 1]) / atr_period, 9)

    closes = df["close"].to_numpy()
    up_band = center - factor * atr
    down_band = center + factor * atr
    directions = np.ones(n, dtype=float)
    for i in range(1, n):
        prev_up_band = up_band[i - 1]
        prev_down_band = down_band[i - 1]
        if closes[i - 1] > prev_up_band:
            up_band[i] = np.fmax(up_band[i], prev_up_band)
        if closes[i - 1] < prev_down_band:
            down_band[i] = np.fmin(down_band[i], prev_down_band)

        if closes[i] > prev_down_band:
            directions[i] = 1
        elif closes[i] < prev_up_band:
            directions[i] = -1
        else:
            directions[i] = directions[i - 1]

    supertrend = np.round(np.where(directions == 1, up_band, down_band), 9)
    trend = pd.Series(directions, index=df.index)
    buy_signal = (trend == 1) & (trend.shift(1) == -1)
    sell_signal = (trend == -1) & (trend.shift(1) == 1)

    result = pd.DataFrame(
        {
            "supertrend": supertrend,
            "trend": trend,
            "buy_signal": buy_signal,
            "sell_signal": sell_signal,
            "center": center_series,
            "support": support,
            "resistance": resistance,
        }
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    string_cols: list[str] = []
    result = finalize_dataframe(
        result,
        offset=offset,
        fillna=fillna,
        string_columns=string_cols,
    )
    return result


pivot_point_supertrend.__doc__ = """
Name:
    Pivot Point SuperTrend

Description:
    Combines pivot-point derived levels with an ATR-based supertrend implementation.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.pivot_point_supertrend. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    prd = max(int(prd), 1)
    atr_period = max(int(atr_period), 1)
    factor = float(factor)
    high_vals = df['high'].to_numpy()
    low_vals = df['low'].to_numpy()
    idx = i + prd
    pivot_highs[idx] = round(curr_high, 9)
    idx = i + prd

Availability:
    Leading missing rows on the default reference input: 11
    (supertrend, center, resistance); 0 (trend, buy_signal, sell_signal); 26 (support).

Interpretation:
    Read supertrend alongside trend on the same row. The individual fields are described
    below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - prd (int): Used in n - prd. Default is 2.
    - factor (float): Used in factor * atr. Default is 3.0.
    - atr_period (int): ATR window in bars. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``supertrend``, ``trend``, ``buy_signal``, ``sell_signal``, ``center``, ``support``, ``resistance``.

Column meaning + practical usage:
    supertrend:
        Calculation in local variables: np.round(np.where(directions == 1, up_band, down_band), 9)
    trend:
        Trend component. Distinguish the current state from a change of state.
    buy_signal:
        Calculation in local variables: (trend == 1) & (trend.shift(1) == -1)
    sell_signal:
        Calculation in local variables: (trend == -1) & (trend.shift(1) == 1)
    center:
        Calculation in local variables: pd.Series(center, index=df.index)
    support:
        Calculation in local variables: pd.Series(pivot_lows, index=df.index).ffill()
    resistance:
        Calculation in local variables: pd.Series(pivot_highs, index=df.index).ffill()

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['supertrend', 'trend', 'buy_signal', 'sell_signal', 'center', 'support', 'resistance']
    df[columns] = bta.pivot_point_supertrend(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.pivot_point_supertrend(df['high'], df['low'], df['close'])
    df['custom_supertrend'] = result['supertrend']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.pivot_point_supertrend(df['high'], df['low'], df['close']).add_prefix('pivot_point_supertrend_')
    df = df.join(result)

    # Practical usage: select rows where buy_signal is active
    signals = df.loc[df['buy_signal'].fillna(False)]

    # Method 4: Call through the pandas accessor
    result = df.bta.pivot_point_supertrend()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("pivot_point_supertrend", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the pivot_point_supertrend indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["pivot_point_supertrend"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
