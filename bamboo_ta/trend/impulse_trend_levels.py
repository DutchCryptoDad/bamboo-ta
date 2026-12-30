"""Bamboo TA calculations for impulse trend levels."""

# -*- coding: utf-8 -*-
# impulse_trend_levels.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import crossover, crossunder, finalize_dataframe, get_offset, verify_series


def _fmt(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def impulse_trend_levels(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    trend_length: int = 19,
    impulse_lookback: int = 5,
    decay_rate: float = 0.99,
    mad_length: int = 20,
    band_min: float = 1.5,
    band_max: float = 1.9,
    signal_buffer: int = 10,
    retest_cooldown: int = 55,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Impulse Trend Levels [BOSWaves]."""
    trend_length = max(int(trend_length), 5)
    impulse_lookback = max(int(impulse_lookback), 1)
    decay_rate = min(max(float(decay_rate), 0.0), 1.0)
    mad_length = max(int(mad_length), 5)
    band_min = max(float(band_min), 0.0)
    band_max = max(float(band_max), band_min)
    signal_buffer = max(int(signal_buffer), 1)
    retest_cooldown = max(int(retest_cooldown), 1)
    offset = get_offset(offset)

    min_period = max(trend_length, mad_length, impulse_lookback + 1) + 3
    open_ = verify_series(open_, min_period)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    if open_ is None or high is None or low is None or close is None:
        return None

    basis_o = open_.ewm(span=trend_length, adjust=False).mean()
    basis = close.ewm(span=trend_length, adjust=False).mean()

    mean = close.rolling(window=mad_length).mean()
    mad = (close - mean).abs().rolling(window=mad_length).mean()

    raw_impulse = pd.Series(0.0, index=close.index, dtype=float)
    valid = mad > 0
    shifted = close.shift(impulse_lookback)
    raw_impulse.loc[valid & shifted.notna()] = (
        close.loc[valid & shifted.notna()] - shifted.loc[valid & shifted.notna()]
    ) / mad.loc[valid & shifted.notna()]
    abs_raw = raw_impulse.abs()

    impulse_vals = np.zeros(len(close), dtype=float)
    impulse_dir_vals = np.zeros(len(close), dtype=int)
    freshness_vals = np.zeros(len(close), dtype=float)
    band_mult_vals = np.full(len(close), np.nan, dtype=float)
    upper_vals = np.full(len(close), np.nan, dtype=float)
    lower_vals = np.full(len(close), np.nan, dtype=float)
    band_outer_vals = np.full(len(close), np.nan, dtype=float)
    band_inner_vals = np.full(len(close), np.nan, dtype=float)
    signal_state_vals = np.zeros(len(close), dtype=int)
    switch_up_vals = np.zeros(len(close), dtype=int)
    switch_down_vals = np.zeros(len(close), dtype=int)
    bull_retest_vals = np.zeros(len(close), dtype=int)
    bear_retest_vals = np.zeros(len(close), dtype=int)
    bull_level_vals = np.full(len(close), np.nan, dtype=float)
    bear_level_vals = np.full(len(close), np.nan, dtype=float)

    impulse_state = 0.0
    impulse_dir_state = 0
    last_signal = 0
    last_signal_bar = 0
    last_bull_dot = np.nan
    last_bear_dot = np.nan

    long_cond = crossover(close, basis + (mad * band_max)).fillna(False)  # placeholder shape
    short_cond = crossunder(close, basis - (mad * band_max)).fillna(False)

    abs_raw_values = abs_raw.to_numpy()
    raw_impulse_values = raw_impulse.to_numpy()
    basis_values = basis.to_numpy()
    mad_values = mad.to_numpy()
    close_values = close.to_numpy()
    long_cond_values = long_cond.to_numpy()
    short_cond_values = short_cond.to_numpy()
    low_values = low.to_numpy()
    high_values = high.to_numpy()
    for i in range(len(close)):
        ar = float(abs_raw_values[i]) if pd.notna(abs_raw_values[i]) else 0.0
        r = float(raw_impulse_values[i]) if pd.notna(raw_impulse_values[i]) else 0.0
        if ar > 1.0:
            impulse_state = ar
            impulse_dir_state = 1 if r > 0 else -1
        else:
            impulse_state *= decay_rate

        freshness = min(impulse_state / 2.0, 1.0)
        band_mult = band_max - (band_max - band_min) * freshness

        basis_i = basis_values[i]
        mad_i = mad_values[i]
        upper_i = np.nan
        lower_i = np.nan
        if pd.notna(basis_i) and pd.notna(mad_i):
            upper_i = float(basis_i + mad_i * band_mult)
            lower_i = float(basis_i - mad_i * band_mult)

        # Evaluate crossings against dynamic bands at current bar.
        if i > 0 and pd.notna(upper_i) and pd.notna(lower_i):
            prev_upper = upper_vals[i - 1]
            prev_lower = lower_vals[i - 1]
            c = close_values[i]
            c_prev = close_values[i - 1]
            long_cond_i = bool(c > upper_i and pd.notna(prev_upper) and c_prev <= prev_upper)
            short_cond_i = bool(c < lower_i and pd.notna(prev_lower) and c_prev >= prev_lower)
        else:
            long_cond_i = bool(long_cond_values[i])
            short_cond_i = bool(short_cond_values[i])

        prev_signal = last_signal
        if long_cond_i:
            last_signal = 1
        elif short_cond_i:
            last_signal = -1

        switch_up = int(last_signal == 1 and prev_signal == -1)
        switch_down = int(last_signal == -1 and prev_signal == 1)

        if switch_up or switch_down:
            last_signal_bar = i

        band_thickness = float(mad_i * 0.5) if pd.notna(mad_i) else np.nan
        if last_signal == 1:
            band_outer = lower_i
            band_inner = (
                (lower_i + band_thickness)
                if pd.notna(lower_i) and pd.notna(band_thickness)
                else np.nan
            )
        else:
            band_outer = upper_i
            band_inner = (
                (upper_i - band_thickness)
                if pd.notna(upper_i) and pd.notna(band_thickness)
                else np.nan
            )

        far_enough = (i - last_signal_bar) >= signal_buffer
        bull_retest = bool(
            last_signal == 1 and pd.notna(band_inner) and low_values[i] < band_inner and far_enough
        )
        bear_retest = bool(
            last_signal == -1
            and pd.notna(band_inner)
            and high_values[i] > band_inner
            and far_enough
        )

        bull_dot_ok = bull_retest and (
            np.isnan(last_bull_dot) or (i - last_bull_dot) >= retest_cooldown
        )
        bear_dot_ok = bear_retest and (
            np.isnan(last_bear_dot) or (i - last_bear_dot) >= retest_cooldown
        )

        bull_level = np.nan
        bear_level = np.nan

        if bull_dot_ok:
            last_bull_dot = i
        if pd.notna(last_bull_dot) and (i - last_bull_dot) < 50:
            bull_level = low_values[int(last_bull_dot)]

        if bear_dot_ok:
            last_bear_dot = i
        if pd.notna(last_bear_dot) and (i - last_bear_dot) < 50:
            bear_level = high_values[int(last_bear_dot)]

        impulse_vals[i] = impulse_state
        impulse_dir_vals[i] = impulse_dir_state
        freshness_vals[i] = freshness
        band_mult_vals[i] = band_mult
        upper_vals[i] = upper_i
        lower_vals[i] = lower_i
        band_outer_vals[i] = band_outer
        band_inner_vals[i] = band_inner
        signal_state_vals[i] = last_signal
        switch_up_vals[i] = switch_up
        switch_down_vals[i] = switch_down
        bull_retest_vals[i] = int(bull_dot_ok)
        bear_retest_vals[i] = int(bear_dot_ok)
        bull_level_vals[i] = bull_level
        bear_level_vals[i] = bear_level

    suffix = (
        f"{trend_length}_{impulse_lookback}_{_fmt(decay_rate)}_"
        f"{mad_length}_{_fmt(band_min)}_{_fmt(band_max)}_{signal_buffer}_{retest_cooldown}"
    )
    result = pd.DataFrame(
        {
            f"itl_cloud_outer_{suffix}": pd.Series(band_outer_vals, index=close.index, dtype=float),
            f"itl_cloud_inner_{suffix}": pd.Series(band_inner_vals, index=close.index, dtype=float),
            f"itl_signal_state_{suffix}": pd.Series(
                signal_state_vals, index=close.index, dtype=int
            ),
            f"itl_switch_up_{suffix}": pd.Series(switch_up_vals, index=close.index, dtype=int),
            f"itl_switch_down_{suffix}": pd.Series(switch_down_vals, index=close.index, dtype=int),
            f"itl_bull_retest_{suffix}": pd.Series(bull_retest_vals, index=close.index, dtype=int),
            f"itl_bear_retest_{suffix}": pd.Series(bear_retest_vals, index=close.index, dtype=int),
            f"itl_bull_level_{suffix}": pd.Series(bull_level_vals, index=close.index, dtype=float),
            f"itl_bear_level_{suffix}": pd.Series(bear_level_vals, index=close.index, dtype=float),
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    return finalize_dataframe(result, offset=offset, fillna=fillna)


impulse_trend_levels.__doc__ = """
Name:
    Impulse Trend Levels [BOSWaves]

Description:
    Pine Script conversion of "Impulse Trend Levels [BOSWaves]".
        The indicator combines EMA trend basis with a decay-based impulse freshness
        engine and MAD-adaptive bands, then tracks trend switches and delayed retest
        events used by the original script's signal markers.

        Key Features:
        - EMA trend basis from close
        - MAD-based adaptive upper/lower levels with impulse freshness scaling
        - Persistent trend signal state (long/short regime)
        - Trend switch flags (up/down)
        - Retest flags with post-signal buffer and cooldown filtering

        Based on TradingView script:
        "Impulse Trend Levels [BOSWaves]"

Sources:
    Bamboo TA implementation in bamboo_ta.trend.impulse_trend_levels. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    trend_length = max(int(trend_length), 5)
    impulse_lookback = max(int(impulse_lookback), 1)
    decay_rate = min(max(float(decay_rate), 0.0), 1.0)
    mad_length = max(int(mad_length), 5)
    band_min = max(float(band_min), 0.0)
    band_max = max(float(band_max), band_min)
    signal_buffer = max(int(signal_buffer), 1)
    retest_cooldown = max(int(retest_cooldown), 1)

Availability:
    Leading missing rows on the default reference input: 38
    (itl_cloud_outer_19_5_0.99_20_1.5_1.9_10_55, itl_cloud_inner_19_5_0.99_20_1.5_1.9_10_55);
    0 (itl_signal_state_19_5_0.99_20_1.5_1.9_10_55, itl_switch_up_19_5_0.99_20_1.5_1.9_10_55,
    itl_switch_down_19_5_0.99_20_1.5_1.9_10_55, itl_bull_retest_19_5_0.99_20_1.5_1.9_10_55,
    itl_bear_retest_19_5_0.99_20_1.5_1.9_10_55); 141
    (itl_bull_level_19_5_0.99_20_1.5_1.9_10_55); 1200
    (itl_bear_level_19_5_0.99_20_1.5_1.9_10_55).

Interpretation:
    Read itl_cloud_outer_19_5_0.99_20_1.5_1.9_10_55 alongside
    itl_cloud_inner_19_5_0.99_20_1.5_1.9_10_55 on the same row. The individual fields are
    described below.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - trend_length (int): TREND window in bars. Default is 19.
    - impulse_lookback (int): Used in impulse_lookback + 1. Default is 5.
    - decay_rate (float): Used in _fmt(decay_rate). Default is 0.99.
    - mad_length (int): MAD window in bars. Default is 20.
    - band_min (float): Used in _fmt(band_min). Default is 1.5.
    - band_max (float): Used in _fmt(band_max). Default is 1.9.
    - signal_buffer (int): Used in max(int(signal_buffer), 1). Default is 10.
    - retest_cooldown (int): Used in max(int(retest_cooldown), 1). Default is 55.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``itl_cloud_outer_19_5_0.99_20_1.5_1.9_10_55``, ``itl_cloud_inner_19_5_0.99_20_1.5_1.9_10_55``, ``itl_signal_state_19_5_0.99_20_1.5_1.9_10_55``, ``itl_switch_up_19_5_0.99_20_1.5_1.9_10_55``, ``itl_switch_down_19_5_0.99_20_1.5_1.9_10_55``, ``itl_bull_retest_19_5_0.99_20_1.5_1.9_10_55``, ``itl_bear_retest_19_5_0.99_20_1.5_1.9_10_55``, ``itl_bull_level_19_5_0.99_20_1.5_1.9_10_55``, ``itl_bear_level_19_5_0.99_20_1.5_1.9_10_55``.

Column meaning + practical usage:
    itl_cloud_outer_19_5_0.99_20_1.5_1.9_10_55:
        itl cloud outer (Impulse Trend Levels [BOSWaves]). Access this field with
        result['itl_cloud_outer_19_5_0.99_20_1.5_1.9_10_55'].
    itl_cloud_inner_19_5_0.99_20_1.5_1.9_10_55:
        itl cloud inner (Impulse Trend Levels [BOSWaves]). Access this field with
        result['itl_cloud_inner_19_5_0.99_20_1.5_1.9_10_55'].
    itl_signal_state_19_5_0.99_20_1.5_1.9_10_55:
        itl signal state (Impulse Trend Levels [BOSWaves]). Access this field with
        result['itl_signal_state_19_5_0.99_20_1.5_1.9_10_55'].
    itl_switch_up_19_5_0.99_20_1.5_1.9_10_55:
        itl switch up (Impulse Trend Levels [BOSWaves]). Access this field with
        result['itl_switch_up_19_5_0.99_20_1.5_1.9_10_55'].
    itl_switch_down_19_5_0.99_20_1.5_1.9_10_55:
        itl switch down (Impulse Trend Levels [BOSWaves]). Access this field with
        result['itl_switch_down_19_5_0.99_20_1.5_1.9_10_55'].
    itl_bull_retest_19_5_0.99_20_1.5_1.9_10_55:
        itl bull retest (Impulse Trend Levels [BOSWaves]). Access this field with
        result['itl_bull_retest_19_5_0.99_20_1.5_1.9_10_55'].
    itl_bear_retest_19_5_0.99_20_1.5_1.9_10_55:
        itl bear retest (Impulse Trend Levels [BOSWaves]). Access this field with
        result['itl_bear_retest_19_5_0.99_20_1.5_1.9_10_55'].
    itl_bull_level_19_5_0.99_20_1.5_1.9_10_55:
        itl bull level (Impulse Trend Levels [BOSWaves]). Access this field with
        result['itl_bull_level_19_5_0.99_20_1.5_1.9_10_55'].
    itl_bear_level_19_5_0.99_20_1.5_1.9_10_55:
        itl bear level (Impulse Trend Levels [BOSWaves]). Access this field with
        result['itl_bear_level_19_5_0.99_20_1.5_1.9_10_55'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['itl_cloud_outer_19_5_0.99_20_1.5_1.9_10_55', 'itl_cloud_inner_19_5_0.99_20_1.5_1.9_10_55', 'itl_signal_state_19_5_0.99_20_1.5_1.9_10_55', 'itl_switch_up_19_5_0.99_20_1.5_1.9_10_55', 'itl_switch_down_19_5_0.99_20_1.5_1.9_10_55', 'itl_bull_retest_19_5_0.99_20_1.5_1.9_10_55', 'itl_bear_retest_19_5_0.99_20_1.5_1.9_10_55', 'itl_bull_level_19_5_0.99_20_1.5_1.9_10_55', 'itl_bear_level_19_5_0.99_20_1.5_1.9_10_55']
    df[columns] = bta.impulse_trend_levels(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.impulse_trend_levels(df['open'], df['high'], df['low'], df['close'])
    df['custom_itl_cloud_outer_19_5_0.99_20_1.5_1.9_10_55'] = result['itl_cloud_outer_19_5_0.99_20_1.5_1.9_10_55']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.impulse_trend_levels(df['open'], df['high'], df['low'], df['close']).add_prefix('impulse_trend_levels_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.impulse_trend_levels()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'itl_cloud_outer_19_5_0.99_20_1.5_1.9_10_55']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("impulse_trend_levels", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    - Pine logic from: interesting_pinescripts/impulse_trend_levels.pine
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["impulse_trend_levels"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
