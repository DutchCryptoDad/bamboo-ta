"""Bamboo TA calculations for supertrend recovery."""

# -*- coding: utf-8 -*-
# supertrend_recovery.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import calculate_rma, finalize_dataframe, get_offset, verify_series


def _fmt(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def _nanmax2(a: float, b: float) -> float:
    if np.isnan(a) and np.isnan(b):
        return np.nan
    if np.isnan(a):
        return b
    if np.isnan(b):
        return a
    return max(a, b)


def _nanmin2(a: float, b: float) -> float:
    if np.isnan(a) and np.isnan(b):
        return np.nan
    if np.isnan(a):
        return b
    if np.isnan(b):
        return a
    return min(a, b)


def supertrend_recovery(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    multiplier: float = 3.0,
    recovery_alpha: float = 5.0,
    recovery_threshold: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """SuperTrend Recovery [LuxAlgo]."""
    length = max(int(length), 1)
    multiplier = max(float(multiplier), 0.1)
    recovery_alpha = min(max(float(recovery_alpha), 0.1), 100.0) / 100.0
    recovery_threshold = max(float(recovery_threshold), 0.0)
    offset = get_offset(offset)

    min_period = length + 2
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)

    if high is None or low is None or close is None:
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
    atr = calculate_rma(tr, length)

    src = (high + low) / 2.0
    upper_base = src + (multiplier * atr)
    lower_base = src - (multiplier * atr)

    n = len(close)
    band_vals = np.full(n, np.nan, dtype=float)
    trend_vals = np.full(n, np.nan, dtype=float)
    switched_vals = np.zeros(n, dtype=int)

    trend = 1.0
    switch_price = np.nan

    close_values = close.to_numpy()
    upper_base_values = upper_base.to_numpy()
    lower_base_values = lower_base.to_numpy()
    atr_values = atr.to_numpy()
    for i in range(n):
        close_i = float(close_values[i])
        upper_i = float(upper_base_values[i]) if pd.notna(upper_base_values[i]) else np.nan
        lower_i = float(lower_base_values[i]) if pd.notna(lower_base_values[i]) else np.nan
        atr_i = float(atr_values[i]) if pd.notna(atr_values[i]) else np.nan

        prev_band = band_vals[i - 1] if i > 0 else np.nan
        if np.isnan(prev_band):
            prev_band = lower_i if trend == 1.0 else upper_i

        deviation = recovery_threshold * atr_i if pd.notna(atr_i) else np.nan
        is_at_loss = False
        if pd.notna(switch_price) and pd.notna(deviation):
            is_at_loss = (trend == 1.0 and (switch_price - close_i) > deviation) or (
                trend == -1.0 and (close_i - switch_price) > deviation
            )

        previous_trend = trend
        if trend == 1.0:
            target_band = (
                (recovery_alpha * close_i + (1.0 - recovery_alpha) * prev_band)
                if is_at_loss
                else lower_i
            )
            st_band = _nanmax2(target_band, prev_band)
            if pd.notna(st_band) and close_i < st_band:
                trend = -1.0
                st_band = upper_i
                switch_price = close_i
        else:
            target_band = (
                (recovery_alpha * close_i + (1.0 - recovery_alpha) * prev_band)
                if is_at_loss
                else upper_i
            )
            st_band = _nanmin2(target_band, prev_band)
            if pd.notna(st_band) and close_i > st_band:
                trend = 1.0
                st_band = lower_i
                switch_price = close_i

        if i == 0:
            switch_price = close_i

        band_vals[i] = st_band
        trend_vals[i] = trend
        switched_vals[i] = int(trend != previous_trend)

    trend_series = pd.Series(trend_vals, index=close.index, dtype=float)
    trend_changed = pd.Series(switched_vals, index=close.index, dtype=int)
    bull_signal = ((trend_changed == 1) & (trend_series == 1.0)).astype(int)
    bear_signal = ((trend_changed == 1) & (trend_series == -1.0)).astype(int)

    suffix = f"{length}_{_fmt(multiplier)}_{_fmt(recovery_alpha * 100)}_{_fmt(recovery_threshold)}"
    result = pd.DataFrame(
        {
            f"str_band_{suffix}": pd.Series(band_vals, index=close.index, dtype=float),
            f"str_trend_{suffix}": trend_series,
            f"str_trend_changed_{suffix}": trend_changed,
            f"str_bull_signal_{suffix}": bull_signal,
            f"str_bear_signal_{suffix}": bear_signal,
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    return finalize_dataframe(result, offset=offset, fillna=fillna)


supertrend_recovery.__doc__ = """
Name:
    SuperTrend Recovery [LuxAlgo]

Description:
    Pine Script conversion of "SuperTrend Recovery [LuxAlgo]".
        This indicator extends a SuperTrend-style band with a recovery mechanism that
        adapts the active band toward price when a position is at a defined ATR-based loss.

        Key Features:
        - ATR-based base bands on HL2 source
        - Stateful trend regime (+1 bullish, -1 bearish)
        - Recovery logic activated by loss threshold from switch price
        - Trend-switch detection with directional bull/bear signals

        Based on TradingView script:
        "SuperTrend Recovery [LuxAlgo]"

Formula:
    - atr = ATR(length)
        - upper_base = hl2 + multiplier * atr
        - lower_base = hl2 - multiplier * atr
        - When in bull trend:
        band = max(recovery_target_or_lower_base, prev_band)
        flip to bear when close < band
        - When in bear trend:
        band = min(recovery_target_or_upper_base, prev_band)
        flip to bull when close > band
        - Recovery target is active only when loss from switch price exceeds:
        recovery_threshold * atr

Sources:
    Bamboo TA implementation in bamboo_ta.trend.supertrend_recovery. See Description and More
    info for background and references.

Availability:
    Leading missing rows on the default reference input: 9
    (str_band_10_3_5_1); 0 (str_trend_10_3_5_1, str_trend_changed_10_3_5_1,
    str_bull_signal_10_3_5_1, str_bear_signal_10_3_5_1).

Interpretation:
    Read str_band_10_3_5_1 alongside str_trend_10_3_5_1 on the same row. The individual fields
    are described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - multiplier (float): Scale factor for the calculated distance. Default is 3.0.
    - recovery_alpha (float): Used in recovery_alpha * 100. Default is 5.0.
    - recovery_threshold (float): Used in _fmt(recovery_threshold). Default is 1.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``str_band_10_3_5_1``, ``str_trend_10_3_5_1``, ``str_trend_changed_10_3_5_1``, ``str_bull_signal_10_3_5_1``, ``str_bear_signal_10_3_5_1``.

Column meaning + practical usage:
    str_band_10_3_5_1:
        str band (SuperTrend Recovery [LuxAlgo]). Access this field with
        result['str_band_10_3_5_1'].
    str_trend_10_3_5_1:
        str trend (SuperTrend Recovery [LuxAlgo]). Access this field with
        result['str_trend_10_3_5_1'].
    str_trend_changed_10_3_5_1:
        str trend changed (SuperTrend Recovery [LuxAlgo]). Access this field with
        result['str_trend_changed_10_3_5_1'].
    str_bull_signal_10_3_5_1:
        str bull signal (SuperTrend Recovery [LuxAlgo]). Access this field with
        result['str_bull_signal_10_3_5_1'].
    str_bear_signal_10_3_5_1:
        str bear signal (SuperTrend Recovery [LuxAlgo]). Access this field with
        result['str_bear_signal_10_3_5_1'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['str_band_10_3_5_1', 'str_trend_10_3_5_1', 'str_trend_changed_10_3_5_1', 'str_bull_signal_10_3_5_1', 'str_bear_signal_10_3_5_1']
    df[columns] = bta.supertrend_recovery(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.supertrend_recovery(df['high'], df['low'], df['close'])
    df['custom_str_band_10_3_5_1'] = result['str_band_10_3_5_1']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.supertrend_recovery(df['high'], df['low'], df['close']).add_prefix('supertrend_recovery_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'str_band_10_3_5_1']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.supertrend_recovery()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("supertrend_recovery", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    - Pine logic from: interesting_pinescripts/supertrend_recovery.pine
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["supertrend_recovery"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
