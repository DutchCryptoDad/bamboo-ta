"""Bamboo TA calculations for volume weighted trend."""

# -*- coding: utf-8 -*-
# volume_weighted_trend.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import calculate_rma, finalize_dataframe, get_offset, verify_series


def _fmt(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def _resolve_preset(
    vwma_length: int, atr_multiplier: float, preset_config: str
) -> tuple[int, float]:
    if preset_config == "Fast Response":
        return 21, 1.2
    if preset_config == "Smooth Trend":
        return 55, 2.0
    return vwma_length, atr_multiplier


def _vwma(source: pd.Series, volume: pd.Series, length: int) -> pd.Series:
    weighted_sum = (source * volume).rolling(window=length).sum()
    volume_sum = volume.rolling(window=length).sum()
    return weighted_sum / volume_sum


def volume_weighted_trend(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    vwma_length: int = 34,
    atr_multiplier: float = 1.5,
    preset_config: str = "Default",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Volume Weighted Trend [QuantAlgo]."""
    vwma_length = max(int(vwma_length), 5)
    atr_multiplier = max(float(atr_multiplier), 0.5)
    offset = get_offset(offset)

    vwma_length, atr_multiplier = _resolve_preset(vwma_length, atr_multiplier, preset_config)

    min_period = vwma_length + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)

    if high is None or low is None or close is None or volume is None:
        return None

    vwma_basis = _vwma(close, volume, vwma_length)

    prev_close = close.shift(1)
    tr = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr_value = calculate_rma(tr, vwma_length)

    upper_band = vwma_basis + (atr_value * atr_multiplier)
    lower_band = vwma_basis - (atr_value * atr_multiplier)
    upper_mid = (upper_band + vwma_basis) / 2.0
    lower_mid = (lower_band + vwma_basis) / 2.0

    n = len(close)
    trend_direction_values = np.zeros(n, dtype=float)
    current_direction = 0.0
    close_values = close.to_numpy()
    upper_band_values = upper_band.to_numpy()
    lower_band_values = lower_band.to_numpy()
    for i in range(n):
        cl = close_values[i]
        ub = upper_band_values[i]
        lb = lower_band_values[i]
        if pd.notna(cl) and pd.notna(ub) and cl > ub:
            current_direction = 1.0
        elif pd.notna(cl) and pd.notna(lb) and cl < lb:
            current_direction = -1.0
        trend_direction_values[i] = current_direction

    trend_direction = pd.Series(trend_direction_values, index=close.index, dtype=float)
    trend_turned_bullish = (trend_direction == 1.0) & (trend_direction.shift(1) != 1.0)
    trend_turned_bearish = (trend_direction == -1.0) & (trend_direction.shift(1) != -1.0)
    trend_changed = trend_turned_bullish | trend_turned_bearish

    trend_state = pd.Series(
        np.where(
            trend_direction == 1.0,
            "bullish",
            np.where(trend_direction == -1.0, "bearish", "neutral"),
        ),
        index=close.index,
        dtype=object,
    )

    suffix = f"{vwma_length}_{_fmt(atr_multiplier)}"
    result = pd.DataFrame(
        {
            f"vwt_vwma_{suffix}": vwma_basis,
            f"vwt_atr_{suffix}": atr_value,
            f"vwt_upper_band_{suffix}": upper_band,
            f"vwt_lower_band_{suffix}": lower_band,
            f"vwt_upper_mid_{suffix}": upper_mid,
            f"vwt_lower_mid_{suffix}": lower_mid,
            f"vwt_trend_direction_{suffix}": trend_direction,
            f"vwt_trend_state_{suffix}": trend_state,
            f"vwt_trend_changed_{suffix}": trend_changed.astype(int),
            f"vwt_trend_turned_bullish_{suffix}": trend_turned_bullish.astype(int),
            f"vwt_trend_turned_bearish_{suffix}": trend_turned_bearish.astype(int),
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    string_columns = [col for col in result.columns if "state" in col]
    return finalize_dataframe(result, offset=offset, fillna=fillna, string_columns=string_columns)


volume_weighted_trend.__doc__ = """
Name:
    Volume Weighted Trend [QuantAlgo]

Description:
    Pine Script conversion of "Volume Weighted Trend [QuantAlgo]".
        This indicator builds a VWMA baseline and ATR volatility envelope, then tracks
        a persistent trend regime that flips bullish when close breaks above the upper
        band and bearish when close breaks below the lower band.

        Key Features:
        - VWMA basis with volume-aware smoothing
        - ATR (Wilder/RMA) volatility bands
        - Persistent trend state (+1 bull, -1 bear, 0 neutral warm-up)
        - Trend-turn signals and trend-changed flag
        - Preset config support (Default / Fast Response / Smooth Trend)

        Based on TradingView script:
        "Volume Weighted Trend [QuantAlgo]"

Formula:
    - vwma_basis = VWMA(close, vwma_length)
        - atr_value = ATR(vwma_length) using Wilder/RMA smoothing
        - upper_band = vwma_basis + atr_multiplier * atr_value
        - lower_band = vwma_basis - atr_multiplier * atr_value
        - trend_direction is persistent:
        if close > upper_band => 1
        else if close < lower_band => -1
        else keep prior value
        - bullish turn: trend_direction == 1 and trend_direction[1] != 1
        - bearish turn: trend_direction == -1 and trend_direction[1] != -1

Sources:
    Bamboo TA implementation in bamboo_ta.trend.volume_weighted_trend. See Description and
    More info for background and references.

Availability:
    Leading missing rows on the default reference input: 33
    (vwt_vwma_34_1.5, vwt_atr_34_1.5, vwt_upper_band_34_1.5, vwt_lower_band_34_1.5,
    vwt_upper_mid_34_1.5, vwt_lower_mid_34_1.5); 0 (vwt_trend_direction_34_1.5,
    vwt_trend_state_34_1.5, vwt_trend_changed_34_1.5, vwt_trend_turned_bullish_34_1.5,
    vwt_trend_turned_bearish_34_1.5).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - vwma_length (int): VWMA window in bars. Default is 34.
    - atr_multiplier (float): Distance in multiples of average true range. Default is 1.5.
    - preset_config (str): Used in _resolve_preset(vwma_length, atr_multiplier, preset_config). Default is 'Default'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``vwt_vwma_34_1.5``, ``vwt_atr_34_1.5``, ``vwt_upper_band_34_1.5``, ``vwt_lower_band_34_1.5``, ``vwt_upper_mid_34_1.5``, ``vwt_lower_mid_34_1.5``, ``vwt_trend_direction_34_1.5``, ``vwt_trend_state_34_1.5``, ``vwt_trend_changed_34_1.5``, ``vwt_trend_turned_bullish_34_1.5``, ``vwt_trend_turned_bearish_34_1.5``.

Column meaning + practical usage:
    vwt_vwma_34_1.5:
        vwt vwma (Volume Weighted Trend [QuantAlgo]). Access this field with
        result['vwt_vwma_34_1.5'].
    vwt_atr_34_1.5:
        Average true range in price units. Use it as a volatility scale.
    vwt_upper_band_34_1.5:
        vwt upper band (Volume Weighted Trend [QuantAlgo]). Access this field with
        result['vwt_upper_band_34_1.5'].
    vwt_lower_band_34_1.5:
        vwt lower band (Volume Weighted Trend [QuantAlgo]). Access this field with
        result['vwt_lower_band_34_1.5'].
    vwt_upper_mid_34_1.5:
        Central reference line for measuring displacement within the channel.
    vwt_lower_mid_34_1.5:
        Central reference line for measuring displacement within the channel.
    vwt_trend_direction_34_1.5:
        Direction state. Compare with the previous row to isolate transitions.
    vwt_trend_state_34_1.5:
        vwt trend state (Volume Weighted Trend [QuantAlgo]). Access this field with
        result['vwt_trend_state_34_1.5'].
    vwt_trend_changed_34_1.5:
        vwt trend changed (Volume Weighted Trend [QuantAlgo]). Access this field with
        result['vwt_trend_changed_34_1.5'].
    vwt_trend_turned_bullish_34_1.5:
        vwt trend turned bullish (Volume Weighted Trend [QuantAlgo]). Access this field with
        result['vwt_trend_turned_bullish_34_1.5'].
    vwt_trend_turned_bearish_34_1.5:
        vwt trend turned bearish (Volume Weighted Trend [QuantAlgo]). Access this field with
        result['vwt_trend_turned_bearish_34_1.5'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['vwt_vwma_34_1.5', 'vwt_atr_34_1.5', 'vwt_upper_band_34_1.5', 'vwt_lower_band_34_1.5', 'vwt_upper_mid_34_1.5', 'vwt_lower_mid_34_1.5', 'vwt_trend_direction_34_1.5', 'vwt_trend_state_34_1.5', 'vwt_trend_changed_34_1.5', 'vwt_trend_turned_bullish_34_1.5', 'vwt_trend_turned_bearish_34_1.5']
    df[columns] = bta.volume_weighted_trend(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.volume_weighted_trend(df['high'], df['low'], df['close'], df['volume'])
    df['custom_vwt_vwma_34_1.5'] = result['vwt_vwma_34_1.5']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.volume_weighted_trend(df['high'], df['low'], df['close'], df['volume']).add_prefix('volume_weighted_trend_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'vwt_upper_band_34_1.5', 'vwt_lower_band_34_1.5']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.volume_weighted_trend()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_weighted_trend", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    - Pine logic from: interesting_pinescripts/volume_weighted_trend.pine
        - Pine behavior references consulted through Context7 (TradingView Pine Script docs).
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["volume_weighted_trend"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
