"""Volumatic Variable Index Dynamic Average (Series-first API)."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def volumatic_variable_index_dynamic_average(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    *,
    vidya_length: int = 10,
    vidya_momentum: int = 20,
    band_distance: float = 2.0,
    atr_length: int = 200,
    pivot_left_bars: int = 3,
    pivot_right_bars: int = 3,
    smooth_length: int = 15,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Volumatic Variable Index Dynamic Average."""
    vidya_length = max(int(vidya_length), 1)
    vidya_momentum = max(int(vidya_momentum), 1)
    atr_length = max(int(atr_length), 1)
    pivot_left_bars = max(int(pivot_left_bars), 0)
    pivot_right_bars = max(int(pivot_right_bars), 0)
    smooth_length = max(int(smooth_length), 1)

    required = (
        max(
            vidya_length,
            vidya_momentum,
            atr_length,
            smooth_length,
            pivot_left_bars + pivot_right_bars + 1,
        )
        + 1
    )

    open_ = verify_series(open_, required)
    high = verify_series(high, required)
    low = verify_series(low, required)
    close = verify_series(close, required)
    volume = verify_series(volume, required)

    if any(series is None for series in (open_, high, low, close, volume)):
        return None

    offset = get_offset(offset)

    momentum = close.diff()
    pos_momentum = momentum.clip(lower=0)
    neg_momentum = (-momentum).clip(lower=0)

    sum_pos = pos_momentum.rolling(window=vidya_momentum).sum()
    sum_neg = neg_momentum.rolling(window=vidya_momentum).sum()
    denominator = sum_pos + sum_neg
    cmo = (100 * (sum_pos - sum_neg) / denominator).fillna(0.0)
    abs_cmo = cmo.abs()

    alpha = 2.0 / (vidya_length + 1.0)
    vidya_value = pd.Series(index=close.index, dtype=float)
    vidya_value.iloc[0] = close.iloc[0]

    abs_cmo_values = abs_cmo.to_numpy()
    vidya_value_values = vidya_value.to_numpy(copy=True)
    close_values = close.to_numpy()
    for i in range(1, len(close)):
        cmo_val = abs_cmo_values[i]
        prev = vidya_value_values[i - 1]
        if pd.notna(cmo_val):
            adaptive_alpha = alpha * cmo_val / 100.0
            vidya_value_values[i] = adaptive_alpha * close_values[i] + (1 - adaptive_alpha) * prev
        else:
            vidya_value_values[i] = prev
    vidya_value.iloc[:] = vidya_value_values

    vidya_smoothed = vidya_value.rolling(window=smooth_length).mean()

    high_low = high - low
    high_close = (high - close.shift(1)).abs()
    low_close = (low - close.shift(1)).abs()
    tr_array = np.maximum(
        high_low.to_numpy(dtype=float),
        np.maximum(high_close.to_numpy(dtype=float), low_close.to_numpy(dtype=float)),
    )
    true_range = pd.Series(tr_array, index=close.index)

    atr = pd.Series(index=close.index, dtype=float)
    atr.iloc[0] = true_range.iloc[0] if pd.notna(true_range.iloc[0]) else 0.0
    alpha_atr = 1.0 / atr_length
    true_range_values = true_range.to_numpy()
    atr_values = atr.to_numpy(copy=True)
    for i in range(1, len(close)):
        tr_val = true_range_values[i]
        atr_values[i] = (
            alpha_atr * tr_val + (1 - alpha_atr) * atr_values[i - 1]
            if pd.notna(tr_val)
            else atr_values[i - 1]
        )
    atr.iloc[:] = atr_values

    upper_band = vidya_smoothed + atr * band_distance
    lower_band = vidya_smoothed - atr * band_distance

    trend_up = pd.Series(False, index=close.index, dtype=bool)
    upper_band_values = upper_band.to_numpy()
    trend_up_values = trend_up.to_numpy(copy=True)
    lower_band_values = lower_band.to_numpy()
    for i in range(1, len(close)):
        price = close_values[i]
        prev_price = close_values[i - 1]
        if price > upper_band_values[i] and prev_price <= upper_band_values[i - 1]:
            trend_up_values[i] = True
        elif price < lower_band_values[i] and prev_price >= lower_band_values[i - 1]:
            trend_up_values[i] = False
        else:
            trend_up_values[i] = trend_up_values[i - 1]
    trend_up.iloc[:] = trend_up_values

    smoothed_value = upper_band.where(~trend_up, lower_band)

    def pivot(source: pd.Series) -> pd.Series:
        # Last equal extreme wins. Compare on the confirmation bar, then
        # place only the chart marker back at the original extremum.
        center = source.shift(pivot_right_bars)
        left_max = center.rolling(pivot_left_bars + 1).max()
        confirmed = center.eq(left_max)
        if pivot_right_bars:
            confirmed &= center.gt(source.rolling(pivot_right_bars).max())
        return confirmed.fillna(False).shift(-pivot_right_bars, fill_value=False)

    pivot_highs = pivot(high)
    pivot_lows = pivot(-close)

    up_volume = np.where(close > open_, volume, 0.0)
    down_volume = np.where(close < open_, volume, 0.0)

    trend_up_prev = trend_up.shift(1).astype("boolean").fillna(False).astype(bool)
    trend_change_up = trend_up & ~trend_up_prev
    trend_change_down = ~trend_up & trend_up_prev

    cumulative_up_volume = pd.Series(0.0, index=close.index, dtype=float)
    cumulative_down_volume = pd.Series(0.0, index=close.index, dtype=float)
    current_up = 0.0
    current_down = 0.0
    trend_change_up_values = trend_change_up.to_numpy()
    trend_change_down_values = trend_change_down.to_numpy()
    cumulative_up_volume_values = cumulative_up_volume.to_numpy(copy=True)
    cumulative_down_volume_values = cumulative_down_volume.to_numpy(copy=True)
    for i in range(1, len(close)):
        if trend_change_up_values[i] or trend_change_down_values[i]:
            current_up = 0.0
            current_down = 0.0
        current_up += up_volume[i]
        current_down += down_volume[i]
        cumulative_up_volume_values[i] = current_up
        cumulative_down_volume_values[i] = current_down
    cumulative_up_volume.iloc[:] = cumulative_up_volume_values
    cumulative_down_volume.iloc[:] = cumulative_down_volume_values

    avg_volume = (cumulative_up_volume + cumulative_down_volume) / 2.0
    volume_delta_pct = np.where(
        avg_volume > 0,
        (cumulative_up_volume - cumulative_down_volume) / avg_volume * 100.0,
        0.0,
    )

    result = pd.DataFrame(
        {
            "vidya": vidya_value.astype(float),
            "vidya_smoothed": vidya_smoothed.astype(float),
            "upper_band": upper_band.astype(float),
            "lower_band": lower_band.astype(float),
            "smoothed_value": smoothed_value.astype(float),
            "trend_up": trend_up.astype(int),
            "trend_change_up": trend_change_up.astype(int),
            "trend_change_down": trend_change_down.astype(int),
            "pivot_high": pivot_highs.astype(int),
            "pivot_low": pivot_lows.astype(int),
            "up_volume": cumulative_up_volume.astype(float),
            "down_volume": cumulative_down_volume.astype(float),
            "volume_delta_pct": pd.Series(volume_delta_pct, index=close.index).astype(float),
            "atr": atr.astype(float),
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


volumatic_variable_index_dynamic_average.__doc__ = """
Name:
    Volumatic Variable Index Dynamic Average

Description:
    Adaptive VIDYA with ATR bands, pivot detection, and cumulative volume diagnostics.
    pivot_high uses highs and pivot_low uses closing prices. Ties select
    the last extreme in the window. Both markers are plotted on the pivot
    bar. For signals shift only those two columns forward by pivot_right_bars
    with fill_value=0. Other outputs do not depend on these markers.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.volumatic_variable_index_dynamic_average. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    vidya_length = max(int(vidya_length), 1)
    vidya_momentum = max(int(vidya_momentum), 1)
    atr_length = max(int(atr_length), 1)
    pivot_left_bars = max(int(pivot_left_bars), 0)
    pivot_right_bars = max(int(pivot_right_bars), 0)
    smooth_length = max(int(smooth_length), 1)
    required = max(vidya_length, vidya_momentum, atr_length, smooth_length, pivot_left_bars + pivot_right_bars + 1) + 1
    momentum = close.diff()

Availability:
    Leading missing rows on the default reference input: 0
    (vidya, trend_up, trend_change_up, trend_change_down, pivot_high, pivot_low, up_volume,
    down_volume, volume_delta_pct, atr); 14 (vidya_smoothed, upper_band, lower_band,
    smoothed_value).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - vidya_length (int): VIDYA window in bars. Default is 10.
    - vidya_momentum (int): Used in max(int(vidya_momentum), 1). Default is 20.
    - band_distance (float): Used in atr * band_distance. Default is 2.0.
    - atr_length (int): Window for average true range in bars. Default is 200.
    - pivot_left_bars (int): Used in pivot_left_bars + 1. Default is 3.
    - pivot_right_bars (int): Used in max(int(pivot_right_bars), 0). Default is 3.
    - smooth_length (int): SMOOTH window in bars. Default is 15.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``vidya``, ``vidya_smoothed``, ``upper_band``, ``lower_band``, ``smoothed_value``, ``trend_up``, ``trend_change_up``, ``trend_change_down``, ``pivot_high``, ``pivot_low``, ``up_volume``, ``down_volume``, ``volume_delta_pct``, ``atr``.

Column meaning + practical usage:
    vidya:
        Calculation in local variables: vidya_value.astype(float)
    vidya_smoothed:
        Calculation in local variables: vidya_smoothed.astype(float)
    upper_band:
        Calculation in local variables: upper_band.astype(float)
    lower_band:
        Calculation in local variables: lower_band.astype(float)
    smoothed_value:
        Calculation in local variables: smoothed_value.astype(float)
    trend_up:
        One when pd.Series(False, index=close.index, dtype=bool), otherwise zero.
    trend_change_up:
        One when trend_up & ~trend_up_prev, otherwise zero.
    trend_change_down:
        One when ~trend_up & trend_up_prev, otherwise zero.
    pivot_high:
        One when pivot(high), otherwise zero.
    pivot_low:
        One when pivot(-close), otherwise zero.
    up_volume:
        Calculation in local variables: cumulative_up_volume.astype(float)
    down_volume:
        Calculation in local variables: cumulative_down_volume.astype(float)
    volume_delta_pct:
        Calculation in local variables: pd.Series(volume_delta_pct,
        index=close.index).astype(float)
    atr:
        Average true range in price units. Use it as a volatility scale.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['vidya', 'vidya_smoothed', 'upper_band', 'lower_band', 'smoothed_value', 'trend_up', 'trend_change_up', 'trend_change_down', 'pivot_high', 'pivot_low', 'up_volume', 'down_volume', 'volume_delta_pct', 'atr']
    df[columns] = bta.volumatic_variable_index_dynamic_average(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.volumatic_variable_index_dynamic_average(df['open'], df['high'], df['low'], df['close'], df['volume'])
    df['custom_vidya'] = result['vidya']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.volumatic_variable_index_dynamic_average(df['open'], df['high'], df['low'], df['close'], df['volume']).add_prefix('volumatic_variable_index_dynamic_average_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.volumatic_variable_index_dynamic_average()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'upper_band', 'lower_band']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volumatic_variable_index_dynamic_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for volumatic_variable_index_dynamic_average."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["volumatic_variable_index_dynamic_average"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as err:
        print(f"Error during testing: {err}")


if __name__ == "__main__":
    test()
