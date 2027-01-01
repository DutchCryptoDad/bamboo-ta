# -*- coding: utf-8 -*-
"""
HalfTrend indicator (Python port of TradingView Pine Script)

This implementation follows the Bamboo-TA Series-first API and is self-contained
using only the utilities in `bamboo_ta.utils`.

Parameters mirror the original Pine Script: `amplitude` and `channel_deviation`.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
    calculate_sma,
    calculate_rma,
    generate_column_name,
)


def halftrend(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    amplitude: int = 2,
    channel_deviation: int = 2,
    atr_length: int = 100,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """HalfTrend."""
    # Validate inputs
    high = verify_series(high, amplitude)
    low = verify_series(low, amplitude)
    close = verify_series(close, amplitude)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    length = len(close)

    # Precompute helpers
    # Rolling highest/lowest over `amplitude` bars (includes current bar)
    high_price = high.rolling(window=amplitude, min_periods=1).max()
    low_price = low.rolling(window=amplitude, min_periods=1).min()

    highma = calculate_sma(high, amplitude)
    lowma = calculate_sma(low, amplitude)

    # ATR: Pine's ta.atr uses RMA (Wilder smoothing) on the True Range
    high_low = high - low
    high_close = (high - close.shift()).abs()
    low_close = (low - close.shift()).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    atr = calculate_rma(true_range, length=atr_length)
    atr2 = atr / 2.0
    dev = channel_deviation * atr2

    # Prepare output arrays
    trend_arr = np.full(length, np.nan)
    ht_arr = np.full(length, np.nan)
    atr_high_arr = np.full(length, np.nan)
    atr_low_arr = np.full(length, np.nan)
    arrow_up_arr = np.full(length, np.nan)
    arrow_down_arr = np.full(length, np.nan)
    buy_arr = np.zeros(length, dtype=bool)
    sell_arr = np.zeros(length, dtype=bool)

    # Internal state variables (scalars updated iteratively)
    trend = 0
    next_trend = 0
    max_low_price = None
    min_high_price = None
    up = np.nan
    down = np.nan
    arrow_up = np.nan
    arrow_down = np.nan

    high_price_values = high_price.to_numpy()
    high_values = high.to_numpy()
    low_price_values = low_price.to_numpy()
    low_values = low.to_numpy()
    highma_values = highma.to_numpy()
    lowma_values = lowma.to_numpy()
    atr2_values = atr2.to_numpy()
    dev_values = dev.to_numpy()
    close_values = close.to_numpy()
    for i in range(length):
        hp = (
            float(high_price_values[i])
            if not pd.isna(high_price_values[i])
            else float(high_values[i])
        )
        lp = (
            float(low_price_values[i]) if not pd.isna(low_price_values[i]) else float(low_values[i])
        )

        hma = float(highma_values[i]) if not pd.isna(highma_values[i]) else float(high_values[i])
        lma = float(lowma_values[i]) if not pd.isna(lowma_values[i]) else float(low_values[i])

        atr2_i = float(atr2_values[i]) if not pd.isna(atr2_values[i]) else 0.0
        dev_i = float(dev_values[i]) if not pd.isna(dev_values[i]) else 0.0

        prev_low = float(low_values[i - 1]) if i > 0 else float(low_values[i])
        prev_high = float(high_values[i - 1]) if i > 0 else float(high_values[i])

        # Initialize state holders on first iteration
        if i == 0:
            max_low_price = prev_low
            min_high_price = prev_high

        # Trend switching logic (ported from Pine Script)
        if next_trend == 1:
            max_low_price = max(lp, max_low_price)

            if (hma < max_low_price) and (float(close_values[i]) < prev_low):
                trend = 1
                next_trend = 0
                min_high_price = hp
        else:
            min_high_price = min(hp, min_high_price)

            if (lma > min_high_price) and (float(close_values[i]) > prev_high):
                trend = 0
                next_trend = 1
                max_low_price = lp

        # Save previous values for comparisons
        trend_prev = trend_arr[i - 1] if i > 0 and not pd.isna(trend_arr[i - 1]) else np.nan

        # Compute up/down and ATR channel endpoints
        if trend == 0:
            if (i > 0) and (not np.isnan(trend_prev)) and (trend_prev != 0):
                # trend changed to 0 from 1
                if np.isnan(down):
                    up = down
                else:
                    up = down
                arrow_up = up - atr2_i
            else:
                if i > 0 and not np.isnan(up):
                    up = max(max_low_price, up)
                else:
                    up = max_low_price

            atr_high = up + dev_i
            atr_low = up - dev_i
        else:
            if (i > 0) and (not np.isnan(trend_prev)) and (trend_prev != 1):
                if np.isnan(up):
                    down = up
                else:
                    down = up
                arrow_down = down + atr2_i
            else:
                if i > 0 and not np.isnan(down):
                    down = min(min_high_price, down)
                else:
                    down = min_high_price

            atr_high = down + dev_i
            atr_low = down - dev_i

        # ht output: up when trend==0 else down
        ht = up if trend == 0 else down

        trend_arr[i] = float(trend)
        ht_arr[i] = float(ht) if not pd.isna(ht) else np.nan
        atr_high_arr[i] = float(atr_high) if not pd.isna(atr_high) else np.nan
        atr_low_arr[i] = float(atr_low) if not pd.isna(atr_low) else np.nan
        arrow_up_arr[i] = float(arrow_up) if not pd.isna(arrow_up) else np.nan
        arrow_down_arr[i] = float(arrow_down) if not pd.isna(arrow_down) else np.nan

        # Signals: buy when arrow_up present and transition 1->0; sell when arrow_down present and transition 0->1
        prev_trend_is_one = (not np.isnan(trend_prev)) and (trend_prev == 1)
        prev_trend_is_zero = (not np.isnan(trend_prev)) and (trend_prev == 0)
        buy_arr[i] = (not pd.isna(arrow_up_arr[i])) and (trend == 0) and prev_trend_is_one
        sell_arr[i] = (not pd.isna(arrow_down_arr[i])) and (trend == 1) and prev_trend_is_zero

    # Build Series for each output
    ht_series = pd.Series(ht_arr, index=close.index)
    atr_high_series = pd.Series(atr_high_arr, index=close.index)
    atr_low_series = pd.Series(atr_low_arr, index=close.index)
    arrow_up_series = pd.Series(arrow_up_arr, index=close.index)
    arrow_down_series = pd.Series(arrow_down_arr, index=close.index)
    buy_series = pd.Series(buy_arr, index=close.index)
    sell_series = pd.Series(sell_arr, index=close.index)

    # Name series
    base_name = generate_column_name(
        "HALFTREND", amplitude=amplitude, channel_deviation=channel_deviation
    )
    if prefix:
        base_name = f"{prefix}_{base_name}"
    ht_series.name = base_name
    atr_high_series.name = base_name + "_ATR_HIGH"
    atr_low_series.name = base_name + "_ATR_LOW"
    arrow_up_series.name = base_name + "_ARROW_UP"
    arrow_down_series.name = base_name + "_ARROW_DOWN"
    buy_series.name = base_name + "_BUY"
    sell_series.name = base_name + "_SELL"

    # Apply offset and fill to each series
    fill_value = resolve_fillna(fillna)
    ht_series = apply_offset_and_fill(ht_series, offset=offset, fillna=fill_value)
    atr_high_series = apply_offset_and_fill(atr_high_series, offset=offset, fillna=fill_value)
    atr_low_series = apply_offset_and_fill(atr_low_series, offset=offset, fillna=fill_value)
    arrow_up_series = apply_offset_and_fill(arrow_up_series, offset=offset, fillna=fill_value)
    arrow_down_series = apply_offset_and_fill(arrow_down_series, offset=offset, fillna=fill_value)
    buy_series = apply_offset_and_fill(buy_series, offset=offset, fillna=fill_value)
    sell_series = apply_offset_and_fill(sell_series, offset=offset, fillna=fill_value)

    # Return a DataFrame with all outputs
    df = pd.DataFrame(
        {
            ht_series.name: ht_series,
            atr_high_series.name: atr_high_series,
            atr_low_series.name: atr_low_series,
            arrow_up_series.name: arrow_up_series,
            arrow_down_series.name: arrow_down_series,
            buy_series.name: buy_series,
            sell_series.name: sell_series,
        }
    )

    return df


halftrend.__doc__ = """
Name:
    HalfTrend

Description:
    HalfTrend is a trend-following channel indicator that tracks directional bias using
        local high/low structure and an ATR-based envelope. It outputs a main trend line,
        upper/lower ATR channel levels, and optional buy/sell transition markers.
        This implementation is a Python port of the TradingView HalfTrend concept and follows
        Bamboo-TA's Series-first API.

        Based on the popular HalfTrend indicator used in TradingView scripts.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.halftrend. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    high_price = high.rolling(window=amplitude, min_periods=1).max()
    low_price = low.rolling(window=amplitude, min_periods=1).min()
    highma = calculate_sma(high, amplitude)
    lowma = calculate_sma(low, amplitude)
    high_low = high - low
    high_close = (high - close.shift()).abs()
    low_close = (low - close.shift()).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)

Availability:
    Leading missing rows on the default reference input: 0
    (HALFTREND_2_2, HALFTREND_2_2_ATR_HIGH, HALFTREND_2_2_ATR_LOW, HALFTREND_2_2_BUY,
    HALFTREND_2_2_SELL); 1200 (HALFTREND_2_2_ARROW_UP, HALFTREND_2_2_ARROW_DOWN).

Interpretation:
    Read HALFTREND_2_2 alongside HALFTREND_2_2_ATR_HIGH on the same row. The individual fields
    are described below.

Parameters:
    - high ('pd.Series'): High prices.
    - low ('pd.Series'): Low prices.
    - close ('pd.Series'): Closing prices.
    - amplitude ('int'): Used in calculate_sma(low, amplitude). Default is 2.
    - channel_deviation ('int'): Used in channel_deviation * atr2. Default is 2.
    - atr_length ('int'): Window for average true range in bars. Default is 100.
    - offset ('int'): Number of rows to shift the result. Default is 0.
    - fillna ('bool | float | str | None'): Optional missing-value fill directive. Default is None.
    - prefix ('str'): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``HALFTREND_2_2``, ``HALFTREND_2_2_ATR_HIGH``, ``HALFTREND_2_2_ATR_LOW``, ``HALFTREND_2_2_ARROW_UP``, ``HALFTREND_2_2_ARROW_DOWN``, ``HALFTREND_2_2_BUY``, ``HALFTREND_2_2_SELL``.

Column meaning + practical usage:
    HALFTREND_2_2:
        HALFTREND (HalfTrend). Access this field with result['HALFTREND_2_2'].
    HALFTREND_2_2_ATR_HIGH:
        HALFTREND 2 2 ATR HIGH (HalfTrend). Access this field with
        result['HALFTREND_2_2_ATR_HIGH'].
    HALFTREND_2_2_ATR_LOW:
        HALFTREND 2 2 ATR LOW (HalfTrend). Access this field with
        result['HALFTREND_2_2_ATR_LOW'].
    HALFTREND_2_2_ARROW_UP:
        HALFTREND 2 2 ARROW UP (HalfTrend). Access this field with
        result['HALFTREND_2_2_ARROW_UP'].
    HALFTREND_2_2_ARROW_DOWN:
        HALFTREND 2 2 ARROW DOWN (HalfTrend). Access this field with
        result['HALFTREND_2_2_ARROW_DOWN'].
    HALFTREND_2_2_BUY:
        HALFTREND 2 2 BUY (HalfTrend). Access this field with result['HALFTREND_2_2_BUY'].
    HALFTREND_2_2_SELL:
        HALFTREND 2 2 SELL (HalfTrend). Access this field with result['HALFTREND_2_2_SELL'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['HALFTREND_2_2', 'HALFTREND_2_2_ATR_HIGH', 'HALFTREND_2_2_ATR_LOW', 'HALFTREND_2_2_ARROW_UP', 'HALFTREND_2_2_ARROW_DOWN', 'HALFTREND_2_2_BUY', 'HALFTREND_2_2_SELL']
    df[columns] = bta.halftrend(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.halftrend(df['high'], df['low'], df['close'])
    df['custom_HALFTREND_2_2'] = result['HALFTREND_2_2']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.halftrend(df['high'], df['low'], df['close']).add_prefix('halftrend_')
    df = df.join(result)

    # Practical usage: select rows where HALFTREND_2_2_BUY is active
    signals = df.loc[df['HALFTREND_2_2_BUY'].fillna(False)]

    # Method 4: Call through the pandas accessor
    result = df.bta.halftrend()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("halftrend", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Smoke test integration harness"""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["halftrend"])  # type: ignore[index]
    except Exception as e:
        print(f"HalfTrend test error: {e}")


if __name__ == "__main__":
    test()
