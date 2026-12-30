"""Bamboo TA calculations for smart pivot trend."""

# -*- coding: utf-8 -*-
# smart_pivot_trend.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import calculate_rma, finalize_dataframe, get_offset, verify_series


def _fmt(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def _pivot_high(series: pd.Series, length: int) -> pd.Series:
    center = series.shift(length)
    max_window = series.rolling(window=(2 * length) + 1, center=True).max()
    return center.where(center.eq(max_window.shift(length)))


def _pivot_low(series: pd.Series, length: int) -> pd.Series:
    center = series.shift(length)
    min_window = series.rolling(window=(2 * length) + 1, center=True).min()
    return center.where(center.eq(min_window.shift(length)))


def smart_pivot_trend(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    swing_length: int = 9,
    lower_level: float = 0.15,
    upper_level: float = 0.85,
    atr_length: int = 14,
    atr_multiplier: float = 4.0,
    smooth_factor: float = 0.3,
    delete_broken: bool = True,
    max_active_levels: int = 500,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Smart Pivot Trend."""
    swing_length = max(int(swing_length), 2)
    lower_level = min(max(float(lower_level), 0.0), 1.0)
    upper_level = min(max(float(upper_level), 0.0), 1.0)
    atr_length = max(int(atr_length), 1)
    atr_multiplier = max(float(atr_multiplier), 0.0)
    smooth_factor = max(float(smooth_factor), 0.0)
    max_active_levels = max(int(max_active_levels), 1)
    offset = get_offset(offset)

    min_period = max((2 * swing_length) + 3, atr_length + 2)
    open_ = verify_series(open_, min_period)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)

    if open_ is None or high is None or low is None or close is None:
        return None

    prev_close = close.shift(1)
    tr = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr_val = calculate_rma(tr, atr_length)

    ph = _pivot_high(high, swing_length)
    pl = _pivot_low(low, swing_length)

    n = len(close)
    range_low_vals = np.full(n, np.nan, dtype=float)
    range_high_vals = np.full(n, np.nan, dtype=float)
    active_level_vals = np.full(n, np.nan, dtype=float)
    trend_vals = np.zeros(n, dtype=int)
    buy_vals = np.zeros(n, dtype=int)
    sell_vals = np.zeros(n, dtype=int)
    bull_break_vals = np.zeros(n, dtype=int)
    bear_break_vals = np.zeros(n, dtype=int)

    last_ph = np.nan
    last_pl = np.nan
    trend = 0
    levels: list[dict] = []  # {"level": float, "is_support": bool, "active": bool}

    close_values = close.to_numpy()
    high_values = high.to_numpy()
    low_values = low.to_numpy()
    open_values = open_.to_numpy()
    atr_val_values = atr_val.to_numpy()
    ph_values = ph.to_numpy()
    pl_values = pl.to_numpy()
    for i in range(n):
        close_i = float(close_values[i])
        high_i = float(high_values[i])
        low_i = float(low_values[i])
        open_i = float(open_values[i])
        atr_i = float(atr_val_values[i]) if pd.notna(atr_val_values[i]) else np.nan

        if pd.notna(ph_values[i]):
            last_ph = float(ph_values[i])
        if pd.notna(pl_values[i]):
            last_pl = float(pl_values[i])

        if (
            pd.notna(last_ph)
            and pd.notna(atr_i)
            and abs(close_i - last_ph) > (atr_multiplier * atr_i)
        ):
            delta = (close_i - last_ph) * smooth_factor
            candidate = last_ph + delta
            last_ph = candidate if close_i >= last_ph else max(candidate, close_i)

        if (
            pd.notna(last_pl)
            and pd.notna(atr_i)
            and abs(close_i - last_pl) > (atr_multiplier * atr_i)
        ):
            delta = (close_i - last_pl) * smooth_factor
            candidate = last_pl + delta
            last_pl = candidate if close_i <= last_pl else min(candidate, close_i)

        if pd.notna(last_pl) and last_pl > close_i:
            last_pl = close_i
        if pd.notna(last_ph) and last_ph < close_i:
            last_ph = close_i

        range_ready = pd.notna(last_ph) and pd.notna(last_pl)
        range_low = last_pl + (last_ph - last_pl) * lower_level if range_ready else np.nan
        range_high = last_pl + (last_ph - last_pl) * upper_level if range_ready else np.nan
        range_low_vals[i] = range_low
        range_high_vals[i] = range_high

        if i == 0:
            cross_up = False
            cross_down = False
        else:
            prev_close_i = float(close_values[i - 1])
            prev_range_high = range_high_vals[i - 1]
            prev_range_low = range_low_vals[i - 1]
            cross_up = (
                pd.notna(range_high)
                and pd.notna(prev_range_high)
                and close_i > range_high
                and prev_close_i <= prev_range_high
            )
            cross_down = (
                pd.notna(range_low)
                and pd.notna(prev_range_low)
                and close_i < range_low
                and prev_close_i >= prev_range_low
            )

        prev_trend = trend
        if range_ready:
            if cross_up:
                trend = 1
            elif cross_down:
                trend = -1

        show_up_signal = trend == 1 and prev_trend != 1
        show_down_signal = trend == -1 and prev_trend != -1
        buy_vals[i] = int(show_up_signal)
        sell_vals[i] = int(show_down_signal)
        trend_vals[i] = trend

        if show_up_signal and pd.notna(last_pl):
            levels.append({"level": float(last_pl), "is_support": True, "active": True})
        elif show_down_signal and pd.notna(last_ph):
            levels.append({"level": float(last_ph), "is_support": False, "active": True})

        if len(levels) > max_active_levels:
            levels = levels[-max_active_levels:]

        broke_up = False
        broke_down = False
        for level_obj in levels:
            if not level_obj["active"]:
                continue
            lvl = level_obj["level"]
            is_support = level_obj["is_support"]
            broken = close_i < lvl if is_support else close_i > lvl
            if broken:
                level_obj["active"] = False
                broke_down = broke_down or is_support
                broke_up = broke_up or (not is_support)

        if delete_broken:
            levels = [x for x in levels if x["active"]]

        bull_break_vals[i] = int(broke_up)
        bear_break_vals[i] = int(broke_down)

        if trend == 1:
            active_level_vals[i] = last_pl
        elif trend == -1:
            active_level_vals[i] = last_ph
        else:
            active_level_vals[i] = np.nan

    suffix = (
        f"{swing_length}_{_fmt(lower_level)}_{_fmt(upper_level)}_{atr_length}_"
        f"{_fmt(atr_multiplier)}_{_fmt(smooth_factor)}"
    )
    result = pd.DataFrame(
        {
            f"spt_active_level_{suffix}": pd.Series(
                active_level_vals, index=close.index, dtype=float
            ),
            f"spt_range_low_{suffix}": pd.Series(range_low_vals, index=close.index, dtype=float),
            f"spt_range_high_{suffix}": pd.Series(range_high_vals, index=close.index, dtype=float),
            f"spt_trend_{suffix}": pd.Series(trend_vals, index=close.index, dtype=int),
            f"spt_buy_signal_{suffix}": pd.Series(buy_vals, index=close.index, dtype=int),
            f"spt_sell_signal_{suffix}": pd.Series(sell_vals, index=close.index, dtype=int),
            f"spt_bull_break_signal_{suffix}": pd.Series(
                bull_break_vals, index=close.index, dtype=int
            ),
            f"spt_bear_break_signal_{suffix}": pd.Series(
                bear_break_vals, index=close.index, dtype=int
            ),
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    return finalize_dataframe(result, offset=offset, fillna=fillna)


smart_pivot_trend.__doc__ = """
Name:
    Smart Pivot Trend

Description:
    Pine Script conversion of "Smart Pivot Trend".
        It combines pivot-based range levels with ATR-guided adaptive pivot chasing to
        determine trend flips and break signals around historical support/resistance levels.

        Key Features:
        - Pivot-high/low anchors with configurable swing length
        - ATR-guided chasing adjustment for stale pivots
        - Dynamic range crossover trend engine (up/down)
        - Historical level break signals (bullish/bearish breaks)
        - Active trend line output for strategy filters

        Based on TradingView script:
        "Smart Pivot Trend"

Formula:
    - Detect confirmed pivots using left/right = swing_length
        - Update `lastPH` / `lastPL` from pivots
        - Apply ATR chasing when distance to pivot exceeds atr_multiplier * ATR:
        pivot += (close - pivot) * smooth_factor with side-aware clamping
        - Build range levels:
        range_low = lastPL + (lastPH-lastPL)*lower_level
        range_high = lastPL + (lastPH-lastPL)*upper_level
        - Trend flips:
        crossover(close, range_high) -> bullish
        crossunder(close, range_low) -> bearish
        - Track historical levels from flip points and emit break signals when crossed

Sources:
    Bamboo TA implementation in bamboo_ta.trend.smart_pivot_trend. See Description and More
    info for background and references.

Availability:
    Leading missing rows on the default reference input: 53
    (spt_active_level_9_0.15_0.85_14_4_0.3); 33 (spt_range_low_9_0.15_0.85_14_4_0.3,
    spt_range_high_9_0.15_0.85_14_4_0.3); 0 (spt_trend_9_0.15_0.85_14_4_0.3,
    spt_buy_signal_9_0.15_0.85_14_4_0.3, spt_sell_signal_9_0.15_0.85_14_4_0.3,
    spt_bull_break_signal_9_0.15_0.85_14_4_0.3, spt_bear_break_signal_9_0.15_0.85_14_4_0.3).

Interpretation:
    Read spt_active_level_9_0.15_0.85_14_4_0.3 alongside spt_range_low_9_0.15_0.85_14_4_0.3 on
    the same row. The individual fields are described below.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - swing_length (int): SWING window in bars. Default is 9.
    - lower_level (float): Used in _fmt(lower_level). Default is 0.15.
    - upper_level (float): Used in _fmt(upper_level). Default is 0.85.
    - atr_length (int): Window for average true range in bars. Default is 14.
    - atr_multiplier (float): Distance in multiples of average true range. Default is 4.0.
    - smooth_factor (float): Used in _fmt(smooth_factor). Default is 0.3.
    - delete_broken (bool): Enable the delete broken option when true. Default is True.
    - max_active_levels (int): Used in max(int(max_active_levels), 1). Default is 500.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``spt_active_level_9_0.15_0.85_14_4_0.3``, ``spt_range_low_9_0.15_0.85_14_4_0.3``, ``spt_range_high_9_0.15_0.85_14_4_0.3``, ``spt_trend_9_0.15_0.85_14_4_0.3``, ``spt_buy_signal_9_0.15_0.85_14_4_0.3``, ``spt_sell_signal_9_0.15_0.85_14_4_0.3``, ``spt_bull_break_signal_9_0.15_0.85_14_4_0.3``, ``spt_bear_break_signal_9_0.15_0.85_14_4_0.3``.

Column meaning + practical usage:
    spt_active_level_9_0.15_0.85_14_4_0.3:
        spt active level (Smart Pivot Trend). Access this field with
        result['spt_active_level_9_0.15_0.85_14_4_0.3'].
    spt_range_low_9_0.15_0.85_14_4_0.3:
        spt range low (Smart Pivot Trend). Access this field with
        result['spt_range_low_9_0.15_0.85_14_4_0.3'].
    spt_range_high_9_0.15_0.85_14_4_0.3:
        spt range high (Smart Pivot Trend). Access this field with
        result['spt_range_high_9_0.15_0.85_14_4_0.3'].
    spt_trend_9_0.15_0.85_14_4_0.3:
        spt trend (Smart Pivot Trend). Access this field with
        result['spt_trend_9_0.15_0.85_14_4_0.3'].
    spt_buy_signal_9_0.15_0.85_14_4_0.3:
        spt buy signal (Smart Pivot Trend). Access this field with
        result['spt_buy_signal_9_0.15_0.85_14_4_0.3'].
    spt_sell_signal_9_0.15_0.85_14_4_0.3:
        spt sell signal (Smart Pivot Trend). Access this field with
        result['spt_sell_signal_9_0.15_0.85_14_4_0.3'].
    spt_bull_break_signal_9_0.15_0.85_14_4_0.3:
        spt bull break signal (Smart Pivot Trend). Access this field with
        result['spt_bull_break_signal_9_0.15_0.85_14_4_0.3'].
    spt_bear_break_signal_9_0.15_0.85_14_4_0.3:
        spt bear break signal (Smart Pivot Trend). Access this field with
        result['spt_bear_break_signal_9_0.15_0.85_14_4_0.3'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['spt_active_level_9_0.15_0.85_14_4_0.3', 'spt_range_low_9_0.15_0.85_14_4_0.3', 'spt_range_high_9_0.15_0.85_14_4_0.3', 'spt_trend_9_0.15_0.85_14_4_0.3', 'spt_buy_signal_9_0.15_0.85_14_4_0.3', 'spt_sell_signal_9_0.15_0.85_14_4_0.3', 'spt_bull_break_signal_9_0.15_0.85_14_4_0.3', 'spt_bear_break_signal_9_0.15_0.85_14_4_0.3']
    df[columns] = bta.smart_pivot_trend(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.smart_pivot_trend(df['open'], df['high'], df['low'], df['close'])
    df['custom_spt_active_level_9_0.15_0.85_14_4_0.3'] = result['spt_active_level_9_0.15_0.85_14_4_0.3']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.smart_pivot_trend(df['open'], df['high'], df['low'], df['close']).add_prefix('smart_pivot_trend_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.smart_pivot_trend()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'spt_active_level_9_0.15_0.85_14_4_0.3']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("smart_pivot_trend", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    - Pine logic from: interesting_pinescripts/smart_pivot_trend.pine
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["smart_pivot_trend"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
