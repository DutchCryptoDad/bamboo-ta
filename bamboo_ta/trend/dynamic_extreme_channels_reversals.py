"""Bamboo TA calculations for dynamic extreme channels reversals."""

# -*- coding: utf-8 -*-
# dynamic_extreme_channels_reversals.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def dynamic_extreme_channels_reversals(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    lookback: int = 20,
    reset_alpha: float = 50.0,
    trailing_mode: bool = False,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Dynamic Extreme Channels & Reversals."""
    lookback = max(int(lookback), 1)
    reset_alpha = min(max(float(reset_alpha), 0.0), 100.0) / 100.0
    offset = get_offset(offset)

    min_period = lookback + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)

    if high is None or low is None or close is None:
        return None

    n = len(close)
    upper_level = np.full(n, np.nan, dtype=float)
    lower_level = np.full(n, np.nan, dtype=float)
    midline = np.full(n, np.nan, dtype=float)
    trend = np.full(n, np.nan, dtype=float)
    trailing_stop = np.full(n, np.nan, dtype=float)

    upper_counter = np.zeros(n, dtype=float)
    lower_counter = np.zeros(n, dtype=float)
    bullish_signal = np.zeros(n, dtype=int)
    bearish_signal = np.zeros(n, dtype=int)

    channel_width = np.full(n, np.nan, dtype=float)
    price_position = np.full(n, np.nan, dtype=float)

    current_upper = float(high.iat[0])
    current_lower = float(low.iat[0])
    current_upper_counter = 0
    current_lower_counter = 0
    current_trend = 0.0

    high_values = high.to_numpy()
    low_values = low.to_numpy()
    close_values = close.to_numpy()
    for i in range(n):
        hi = float(high_values[i])
        lo = float(low_values[i])
        cl = float(close_values[i])

        is_hh = hi >= current_upper
        is_ll = lo <= current_lower

        if hi >= current_upper:
            current_upper = hi
            current_upper_counter = 0
            current_trend = 1.0
        else:
            current_upper_counter += 1
            if current_upper_counter >= lookback:
                current_upper = (current_upper * (1.0 - reset_alpha)) + (hi * reset_alpha)
                current_upper_counter = 0

        if lo <= current_lower:
            current_lower = lo
            current_lower_counter = 0
            current_trend = -1.0
        else:
            current_lower_counter += 1
            if current_lower_counter >= lookback:
                current_lower = (current_lower * (1.0 - reset_alpha)) + (lo * reset_alpha)
                current_lower_counter = 0

        current_mid = (current_upper + current_lower) / 2.0

        upper_level[i] = current_upper
        lower_level[i] = current_lower
        midline[i] = current_mid
        trend[i] = current_trend
        upper_counter[i] = current_upper_counter
        lower_counter[i] = current_lower_counter

        bearish = is_hh and lo < current_mid
        bullish = is_ll and hi > current_mid
        bearish_signal[i] = int(bearish)
        bullish_signal[i] = int(bullish)

        if current_trend == 1.0:
            trailing_stop[i] = current_lower
        elif current_trend == -1.0:
            trailing_stop[i] = current_upper

        if current_lower != 0.0:
            channel_width[i] = ((current_upper - current_lower) / current_lower) * 100.0

        denom = current_upper - current_lower
        if denom != 0.0:
            price_position[i] = ((cl - current_lower) / denom) * 100.0

    trend_text = pd.Series(
        np.where(trend == 1.0, "Bullish", np.where(trend == -1.0, "Bearish", "Neutral")),
        index=close.index,
        dtype=object,
    )

    alpha_label = str(int(reset_alpha * 100))
    suffix = f"{lookback}_{alpha_label}"

    result = pd.DataFrame(
        {
            f"decr_upper_{suffix}": pd.Series(upper_level, index=close.index, dtype=float),
            f"decr_mid_{suffix}": pd.Series(midline, index=close.index, dtype=float),
            f"decr_lower_{suffix}": pd.Series(lower_level, index=close.index, dtype=float),
            f"decr_trend_{suffix}": pd.Series(trend, index=close.index, dtype=float),
            f"decr_trailing_stop_{suffix}": pd.Series(
                trailing_stop, index=close.index, dtype=float
            ),
            f"decr_bullish_signal_{suffix}": pd.Series(
                bullish_signal, index=close.index, dtype=int
            ),
            f"decr_bearish_signal_{suffix}": pd.Series(
                bearish_signal, index=close.index, dtype=int
            ),
            f"decr_channel_width_pct_{suffix}": pd.Series(
                channel_width, index=close.index, dtype=float
            ),
            f"decr_price_position_pct_{suffix}": pd.Series(
                price_position, index=close.index, dtype=float
            ),
            f"decr_upper_counter_{suffix}": pd.Series(
                upper_counter, index=close.index, dtype=float
            ),
            f"decr_lower_counter_{suffix}": pd.Series(
                lower_counter, index=close.index, dtype=float
            ),
            f"decr_trend_text_{suffix}": trend_text,
            f"decr_trailing_mode_{suffix}": pd.Series(
                int(trailing_mode), index=close.index, dtype=int
            ),
        },
        index=close.index,
    )

    if trailing_mode:
        result.loc[:, f"decr_upper_{suffix}"] = np.nan
        result.loc[:, f"decr_mid_{suffix}"] = np.nan
        result.loc[:, f"decr_lower_{suffix}"] = np.nan
    else:
        result.loc[:, f"decr_trailing_stop_{suffix}"] = np.nan

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    string_columns = [col for col in result.columns if "trend_text" in col]
    return finalize_dataframe(result, offset=offset, fillna=fillna, string_columns=string_columns)


dynamic_extreme_channels_reversals.__doc__ = """
Name:
    Dynamic Extreme Channels & Reversals

Description:
    Pine Script conversion of LuxAlgo's Dynamic Extreme Channels & Reversals.
        The indicator tracks adaptive upper/lower extremes using stateful counters,
        resets levels after a configurable lookback timeout, and emits reversal
        signals when fresh extremes reject through the channel midline.

        Key Features:
        - Stateful extreme tracking (no rolling max/min)
        - Timed reset interpolation via `reset_alpha`
        - Midline and trend regime detection
        - Reversal signals (bullish/bearish)
        - Optional trailing-stop mode output
        - Channel width and price position dashboard metrics

        Based on LuxAlgo TradingView script:
        "Dynamic Extreme Channels & Reversals [LuxAlgo]"

Sources:
    Bamboo TA implementation in bamboo_ta.trend.dynamic_extreme_channels_reversals. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    lookback = max(int(lookback), 1)
    reset_alpha = min(max(float(reset_alpha), 0.0), 100.0) / 100.0
    min_period = lookback + 1
    current_upper = float(high.iat[0])
    current_lower = float(low.iat[0])
    high_values = high.to_numpy()
    low_values = low.to_numpy()
    close_values = close.to_numpy()

Availability:
    Leading missing rows on the default reference input: 0
    (decr_upper_20_50, decr_mid_20_50, decr_lower_20_50, decr_trend_20_50,
    decr_bullish_signal_20_50, decr_bearish_signal_20_50, decr_channel_width_pct_20_50,
    decr_price_position_pct_20_50, decr_upper_counter_20_50, decr_lower_counter_20_50,
    decr_trend_text_20_50, decr_trailing_mode_20_50); 1200 (decr_trailing_stop_20_50).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - lookback (int): Number of bars to examine. Default is 20.
    - reset_alpha (float): Used in hi * reset_alpha. Default is 50.0.
    - trailing_mode (bool): Used in pd.Series(int(trailing_mode), index=close.index, dtype=int). Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``decr_upper_20_50``, ``decr_mid_20_50``, ``decr_lower_20_50``, ``decr_trend_20_50``, ``decr_trailing_stop_20_50``, ``decr_bullish_signal_20_50``, ``decr_bearish_signal_20_50``, ``decr_channel_width_pct_20_50``, ``decr_price_position_pct_20_50``, ``decr_upper_counter_20_50``, ``decr_lower_counter_20_50``, ``decr_trend_text_20_50``, ``decr_trailing_mode_20_50``.

Column meaning + practical usage:
    decr_upper_20_50:
        Upper boundary. Compare the input with this level to identify excursions above the band.
    decr_mid_20_50:
        Central reference line for measuring displacement within the channel.
    decr_lower_20_50:
        Lower boundary. Compare the input with this level to identify excursions below the band.
    decr_trend_20_50:
        decr trend (Dynamic Extreme Channels & Reversals). Access this field with
        result['decr_trend_20_50'].
    decr_trailing_stop_20_50:
        Stop level in price units. Check which side of the position it applies to.
    decr_bullish_signal_20_50:
        decr bullish signal (Dynamic Extreme Channels & Reversals). Access this field with
        result['decr_bullish_signal_20_50'].
    decr_bearish_signal_20_50:
        decr bearish signal (Dynamic Extreme Channels & Reversals). Access this field with
        result['decr_bearish_signal_20_50'].
    decr_channel_width_pct_20_50:
        decr channel width pct (Dynamic Extreme Channels & Reversals). Access this field with
        result['decr_channel_width_pct_20_50'].
    decr_price_position_pct_20_50:
        decr price position pct (Dynamic Extreme Channels & Reversals). Access this field with
        result['decr_price_position_pct_20_50'].
    decr_upper_counter_20_50:
        decr upper counter (Dynamic Extreme Channels & Reversals). Access this field with
        result['decr_upper_counter_20_50'].
    decr_lower_counter_20_50:
        decr lower counter (Dynamic Extreme Channels & Reversals). Access this field with
        result['decr_lower_counter_20_50'].
    decr_trend_text_20_50:
        decr trend text (Dynamic Extreme Channels & Reversals). Access this field with
        result['decr_trend_text_20_50'].
    decr_trailing_mode_20_50:
        decr trailing mode (Dynamic Extreme Channels & Reversals). Access this field with
        result['decr_trailing_mode_20_50'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['decr_upper_20_50', 'decr_mid_20_50', 'decr_lower_20_50', 'decr_trend_20_50', 'decr_trailing_stop_20_50', 'decr_bullish_signal_20_50', 'decr_bearish_signal_20_50', 'decr_channel_width_pct_20_50', 'decr_price_position_pct_20_50', 'decr_upper_counter_20_50', 'decr_lower_counter_20_50', 'decr_trend_text_20_50', 'decr_trailing_mode_20_50']
    df[columns] = bta.dynamic_extreme_channels_reversals(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.dynamic_extreme_channels_reversals(df['high'], df['low'], df['close'])
    df['custom_decr_upper_20_50'] = result['decr_upper_20_50']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.dynamic_extreme_channels_reversals(df['high'], df['low'], df['close']).add_prefix('dynamic_extreme_channels_reversals_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'decr_upper_20_50', 'decr_lower_20_50']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.dynamic_extreme_channels_reversals()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("dynamic_extreme_channels_reversals", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["dynamic_extreme_channels_reversals"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
