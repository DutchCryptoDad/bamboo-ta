"""Bamboo TA calculations for z score predictive zones."""

# -*- coding: utf-8 -*-
# z_score_predictive_zones.py

from collections import deque

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    calculate_rma,
    calculate_stdev,
    calculate_sma,
    finalize_dataframe,
    get_offset,
    verify_series,
)


def _fmt(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def _vwma(source: pd.Series, volume: pd.Series, length: int) -> pd.Series:
    weighted_sum = (source * volume).rolling(window=length).sum()
    volume_sum = volume.rolling(window=length).sum()
    return weighted_sum / volume_sum


def z_score_predictive_zones(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 50,
    smooth: int = 10,
    history_depth: int = 25,
    z_threshold: float = 1.5,
    zone_width: float = 0.5,
    signal_atr_length: int = 30,
    signal_atr_multiplier: float = 0.8,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Z-Score Predictive Zones [AlgoPoint]."""
    length = max(int(length), 1)
    smooth = max(int(smooth), 1)
    history_depth = max(int(history_depth), 1)
    z_threshold = max(float(z_threshold), 0.0)
    zone_width = max(float(zone_width), 0.0)
    signal_atr_length = max(int(signal_atr_length), 1)
    signal_atr_multiplier = max(float(signal_atr_multiplier), 0.0)
    offset = get_offset(offset)

    min_period = max(length, smooth, signal_atr_length, 4) + 2
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)

    if high is None or low is None or close is None or volume is None:
        return None

    mean = calculate_sma(close, length)
    std_dev = calculate_stdev(close, length, ddof=0)
    raw_z = (close - mean) / std_dev
    z_score = _vwma(raw_z, volume, smooth)

    # Pine ta.pivothigh/ta.pivotlow(1,1): pivot value becomes available 1 bar later.
    pivot_center = z_score.shift(1)
    ph = pivot_center.where((pivot_center > z_score.shift(2)) & (pivot_center >= z_score))
    pl = pivot_center.where((pivot_center < z_score.shift(2)) & (pivot_center <= z_score))

    z_thresh_top = z_threshold
    z_thresh_bot = -z_threshold
    valid_top_reversal = ph.notna() & (ph > z_thresh_top)
    valid_bot_reversal = pl.notna() & (pl < z_thresh_bot)

    n = len(close)
    avg_top_values = np.full(n, np.nan, dtype=float)
    avg_bot_values = np.full(n, np.nan, dtype=float)
    top_reversals: deque[float] = deque(maxlen=history_depth)
    bot_reversals: deque[float] = deque(maxlen=history_depth)

    valid_top_reversal_values = valid_top_reversal.to_numpy()
    ph_values = ph.to_numpy()
    valid_bot_reversal_values = valid_bot_reversal.to_numpy()
    pl_values = pl.to_numpy()
    # The means change only when their respective queues receive a pivot.
    top_mean, bot_mean = 2.0, -2.0
    for i in range(n):
        if valid_top_reversal_values[i]:
            top_reversals.append(float(ph_values[i]))
            top_mean = float(np.mean(top_reversals))
        if valid_bot_reversal_values[i]:
            bot_reversals.append(float(pl_values[i]))
            bot_mean = float(np.mean(bot_reversals))

        avg_top_values[i] = top_mean
        avg_bot_values[i] = bot_mean

    avg_top_level = pd.Series(avg_top_values, index=close.index, dtype=float)
    avg_bot_level = pd.Series(avg_bot_values, index=close.index, dtype=float)

    # Price-space dynamic zones from Z-score levels.
    res_band_low = mean + (avg_top_level * std_dev)
    res_band_high = mean + ((avg_top_level + zone_width) * std_dev)
    sup_band_high = mean + (avg_bot_level * std_dev)
    sup_band_low = mean + ((avg_bot_level - zone_width) * std_dev)

    res_band_low_vwma = _vwma(res_band_low, volume, 4)
    res_band_high_vwma = _vwma(res_band_high, volume, 4)
    sup_band_high_vwma = _vwma(sup_band_high, volume, 4)
    sup_band_low_vwma = _vwma(sup_band_low, volume, 4)

    short_signal = (high > res_band_low) & (~(high.shift(1) > res_band_low.shift(1)))
    long_signal = (low < sup_band_high) & (~(low.shift(1) < sup_band_high.shift(1)))

    prev_close = close.shift(1)
    tr = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr_signal = calculate_rma(tr, signal_atr_length)
    long_signal_y = low - (atr_signal * signal_atr_multiplier)
    short_signal_y = high + (atr_signal * signal_atr_multiplier)

    suffix = (
        f"{length}_{smooth}_{history_depth}_{_fmt(z_threshold)}_"
        f"{_fmt(zone_width)}_{signal_atr_length}_{_fmt(signal_atr_multiplier)}"
    )

    result = pd.DataFrame(
        {
            f"zspz_z_score_{suffix}": z_score,
            f"zspz_avg_top_level_{suffix}": avg_top_level,
            f"zspz_avg_bot_level_{suffix}": avg_bot_level,
            f"zspz_top_zone_upper_{suffix}": avg_top_level + zone_width,
            f"zspz_bot_zone_lower_{suffix}": avg_bot_level - zone_width,
            f"zspz_res_band_low_{suffix}": res_band_low_vwma,
            f"zspz_res_band_high_{suffix}": res_band_high_vwma,
            f"zspz_sup_band_high_{suffix}": sup_band_high_vwma,
            f"zspz_sup_band_low_{suffix}": sup_band_low_vwma,
            f"zspz_long_signal_{suffix}": long_signal.astype(int),
            f"zspz_short_signal_{suffix}": short_signal.astype(int),
            f"zspz_long_signal_y_{suffix}": long_signal_y,
            f"zspz_short_signal_y_{suffix}": short_signal_y,
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    return finalize_dataframe(result, offset=offset, fillna=fillna)


z_score_predictive_zones.__doc__ = """
Name:
    Z-Score Predictive Zones [AlgoPoint]

Description:
    Pine Script conversion of "Z-Score Predictive Zones [AlgoPoint]".
        The indicator builds a smoothed Z-Score oscillator and tracks qualified
        pivot reversals above/below configurable thresholds. It then averages recent
        reversal levels to create adaptive support/resistance zones in oscillator-space
        and reverse-engineered price-space bands for chart overlays.

        Key Features:
        - Smoothed Z-score oscillator via VWMA
        - Threshold-filtered pivot highs/lows (1-left, 1-right pivot logic)
        - Dynamic average reversal levels with bounded history depth
        - Reverse-engineered price bands from mean/stdev and zone levels
        - Long/short zone-entry signals and optional label Y-coordinates

        Based on TradingView script:
        "Z-Score Predictive Zones [AlgoPoint]"

Formula:
    - mean = SMA(close, length)
        - std_dev = STDEV(close, length, ddof=0)
        - raw_z = (close - mean) / std_dev
        - z_score = VWMA(raw_z, smooth)
        - Detect pivots with 1-left / 1-right logic, then keep threshold-qualified values:
        ph > +z_threshold, pl < -z_threshold
        - Maintain rolling reversal queues (size=history_depth) and use queue averages:
        avg_top_level, avg_bot_level
        - Convert zone levels to price space:
        mean + (zone_level * std_dev), with +/- zone_width extension
        - Signals:
        short when high crosses above resistance-low band,
        long when low crosses below support-high band.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.z_score_predictive_zones. See Description and
    More info for background and references.

Availability:
    Leading missing rows on the default reference input: 58
    (zspz_z_score_50_10_25_1.5_0.5_30_0.8); 0 (zspz_avg_top_level_50_10_25_1.5_0.5_30_0.8,
    zspz_avg_bot_level_50_10_25_1.5_0.5_30_0.8, zspz_top_zone_upper_50_10_25_1.5_0.5_30_0.8,
    zspz_bot_zone_lower_50_10_25_1.5_0.5_30_0.8, zspz_long_signal_50_10_25_1.5_0.5_30_0.8,
    zspz_short_signal_50_10_25_1.5_0.5_30_0.8); 52 (zspz_res_band_low_50_10_25_1.5_0.5_30_0.8,
    zspz_res_band_high_50_10_25_1.5_0.5_30_0.8, zspz_sup_band_high_50_10_25_1.5_0.5_30_0.8,
    zspz_sup_band_low_50_10_25_1.5_0.5_30_0.8); 29
    (zspz_long_signal_y_50_10_25_1.5_0.5_30_0.8, zspz_short_signal_y_50_10_25_1.5_0.5_30_0.8).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - length (int): Primary lookback length. Default is 50.
    - smooth (int): Used in max(int(smooth), 1). Default is 10.
    - history_depth (int): Used in max(int(history_depth), 1). Default is 25.
    - z_threshold (float): Used in _fmt(z_threshold). Default is 1.5.
    - zone_width (float): Used in _fmt(zone_width). Default is 0.5.
    - signal_atr_length (int): SIGNAL ATR window in bars. Default is 30.
    - signal_atr_multiplier (float): Used in _fmt(signal_atr_multiplier). Default is 0.8.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``zspz_z_score_50_10_25_1.5_0.5_30_0.8``, ``zspz_avg_top_level_50_10_25_1.5_0.5_30_0.8``, ``zspz_avg_bot_level_50_10_25_1.5_0.5_30_0.8``, ``zspz_top_zone_upper_50_10_25_1.5_0.5_30_0.8``, ``zspz_bot_zone_lower_50_10_25_1.5_0.5_30_0.8``, ``zspz_res_band_low_50_10_25_1.5_0.5_30_0.8``, ``zspz_res_band_high_50_10_25_1.5_0.5_30_0.8``, ``zspz_sup_band_high_50_10_25_1.5_0.5_30_0.8``, ``zspz_sup_band_low_50_10_25_1.5_0.5_30_0.8``, ``zspz_long_signal_50_10_25_1.5_0.5_30_0.8``, ``zspz_short_signal_50_10_25_1.5_0.5_30_0.8``, ``zspz_long_signal_y_50_10_25_1.5_0.5_30_0.8``, ``zspz_short_signal_y_50_10_25_1.5_0.5_30_0.8``.

Column meaning + practical usage:
    zspz_z_score_50_10_25_1.5_0.5_30_0.8:
        zspz z score (Z-Score Predictive Zones [AlgoPoint]). Access this field with
        result['zspz_z_score_50_10_25_1.5_0.5_30_0.8'].
    zspz_avg_top_level_50_10_25_1.5_0.5_30_0.8:
        zspz avg top level (Z-Score Predictive Zones [AlgoPoint]). Access this field with
        result['zspz_avg_top_level_50_10_25_1.5_0.5_30_0.8'].
    zspz_avg_bot_level_50_10_25_1.5_0.5_30_0.8:
        zspz avg bot level (Z-Score Predictive Zones [AlgoPoint]). Access this field with
        result['zspz_avg_bot_level_50_10_25_1.5_0.5_30_0.8'].
    zspz_top_zone_upper_50_10_25_1.5_0.5_30_0.8:
        Upper boundary. Compare the input with this level to identify excursions above the band.
    zspz_bot_zone_lower_50_10_25_1.5_0.5_30_0.8:
        Lower boundary. Compare the input with this level to identify excursions below the band.
    zspz_res_band_low_50_10_25_1.5_0.5_30_0.8:
        zspz res band low (Z-Score Predictive Zones [AlgoPoint]). Access this field with
        result['zspz_res_band_low_50_10_25_1.5_0.5_30_0.8'].
    zspz_res_band_high_50_10_25_1.5_0.5_30_0.8:
        zspz res band high (Z-Score Predictive Zones [AlgoPoint]). Access this field with
        result['zspz_res_band_high_50_10_25_1.5_0.5_30_0.8'].
    zspz_sup_band_high_50_10_25_1.5_0.5_30_0.8:
        zspz sup band high (Z-Score Predictive Zones [AlgoPoint]). Access this field with
        result['zspz_sup_band_high_50_10_25_1.5_0.5_30_0.8'].
    zspz_sup_band_low_50_10_25_1.5_0.5_30_0.8:
        zspz sup band low (Z-Score Predictive Zones [AlgoPoint]). Access this field with
        result['zspz_sup_band_low_50_10_25_1.5_0.5_30_0.8'].
    zspz_long_signal_50_10_25_1.5_0.5_30_0.8:
        zspz long signal (Z-Score Predictive Zones [AlgoPoint]). Access this field with
        result['zspz_long_signal_50_10_25_1.5_0.5_30_0.8'].
    zspz_short_signal_50_10_25_1.5_0.5_30_0.8:
        zspz short signal (Z-Score Predictive Zones [AlgoPoint]). Access this field with
        result['zspz_short_signal_50_10_25_1.5_0.5_30_0.8'].
    zspz_long_signal_y_50_10_25_1.5_0.5_30_0.8:
        zspz long signal y (Z-Score Predictive Zones [AlgoPoint]). Access this field with
        result['zspz_long_signal_y_50_10_25_1.5_0.5_30_0.8'].
    zspz_short_signal_y_50_10_25_1.5_0.5_30_0.8:
        zspz short signal y (Z-Score Predictive Zones [AlgoPoint]). Access this field with
        result['zspz_short_signal_y_50_10_25_1.5_0.5_30_0.8'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['zspz_z_score_50_10_25_1.5_0.5_30_0.8', 'zspz_avg_top_level_50_10_25_1.5_0.5_30_0.8', 'zspz_avg_bot_level_50_10_25_1.5_0.5_30_0.8', 'zspz_top_zone_upper_50_10_25_1.5_0.5_30_0.8', 'zspz_bot_zone_lower_50_10_25_1.5_0.5_30_0.8', 'zspz_res_band_low_50_10_25_1.5_0.5_30_0.8', 'zspz_res_band_high_50_10_25_1.5_0.5_30_0.8', 'zspz_sup_band_high_50_10_25_1.5_0.5_30_0.8', 'zspz_sup_band_low_50_10_25_1.5_0.5_30_0.8', 'zspz_long_signal_50_10_25_1.5_0.5_30_0.8', 'zspz_short_signal_50_10_25_1.5_0.5_30_0.8', 'zspz_long_signal_y_50_10_25_1.5_0.5_30_0.8', 'zspz_short_signal_y_50_10_25_1.5_0.5_30_0.8']
    df[columns] = bta.z_score_predictive_zones(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.z_score_predictive_zones(df['high'], df['low'], df['close'], df['volume'])
    df['custom_zspz_z_score_50_10_25_1.5_0.5_30_0.8'] = result['zspz_z_score_50_10_25_1.5_0.5_30_0.8']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.z_score_predictive_zones(df['high'], df['low'], df['close'], df['volume']).add_prefix('z_score_predictive_zones_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'zspz_top_zone_upper_50_10_25_1.5_0.5_30_0.8', 'zspz_bot_zone_lower_50_10_25_1.5_0.5_30_0.8']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.z_score_predictive_zones()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("z_score_predictive_zones", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    - Pine logic from: interesting_pinescripts/z-score_predictive_zones.pine
        - Pine behavior references consulted through Context7 (TradingView Pine Script v5 docs).
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["z_score_predictive_zones"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
