"""Bamboo TA calculations for frama channel."""

# -*- coding: utf-8 -*-
# frama_channel.py
import math
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def frama_channel(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 26,
    distance: float = 1.5,
    volatility_period: int = 200,
    smoothing: int = 5,
    color_candles: bool = True,
    signals_data: str = "Price",
    volume: pd.Series | None = None,
    debug: bool = False,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """FRAMA Channel."""
    base_length = int(length) if length > 0 else 26
    frama_length = base_length if base_length % 2 == 0 else base_length + 1
    distance = float(distance)
    volatility_period = max(int(volatility_period), 1)
    smoothing = max(int(smoothing), 1)
    offset = get_offset(offset)

    min_period = max(frama_length, volatility_period)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)

    if high is None or low is None or close is None:
        return None

    signals_mode = (signals_data or "Price").strip().lower()
    volume_series = None
    if signals_mode == "average volume":
        volume_series = verify_series(volume, 10)
        if volume_series is None:
            raise ValueError("Volume data is required when signals_data='Average Volume'")
    else:
        signals_mode = "price"

    price = (high + low) / 2
    volatility = (high - low).rolling(window=volatility_period).mean()

    # We must follow PineScript ordering: the FRAMA recurrence uses the previous
    # smoothed `Filt` value (not the previous raw FRAMA). To match that, compute
    # raw + smoothed values per-bar in one pass.
    frama_raw: list[float] = []
    frama_smoothed: list[float] = []
    debug_info: list[dict[str, float]] = []

    # helper for per-bar smoothing window
    smooth_window: list[float] = []

    price_values = price.to_numpy()
    high_values = high.to_numpy()
    low_values = low.to_numpy()
    for i in range(len(close)):
        current_price = price_values[i]

        # compute raw FRAMA component
        if i == 0:
            raw_val = current_price
        elif i < frama_length:
            # warm-up smoothing factor similarly to common EMA init
            alpha_init = 2.0 / (i + 1)
            prev_smoothed = (
                frama_smoothed[len(frama_smoothed) - 1] if frama_smoothed else current_price
            )
            raw_val = alpha_init * current_price + (1 - alpha_init) * prev_smoothed
        else:
            window_start = i - frama_length + 1
            highs = high_values[window_start : i + 1]
            lows = low_values[window_start : i + 1]

            highest_high = np.max(highs)
            lowest_low = np.min(lows)
            n3 = (highest_high - lowest_low) / frama_length

            half_n = frama_length // 2
            # Pine's indexing takes the most recent half (current..), so select
            # the last half of our window as the "first" half and the first half
            # as the "second" to mirror Pine's semantics.
            recent_highs = highs[half_n:]
            recent_lows = lows[half_n:]
            older_highs = highs[:half_n]
            older_lows = lows[:half_n]

            n1 = (np.max(recent_highs) - np.min(recent_lows)) / half_n
            n2 = (np.max(older_highs) - np.min(older_lows)) / half_n

            if n1 > 0 and n2 > 0 and n3 > 0:
                try:
                    dimen = (math.log(n1 + n2) - math.log(n3)) / math.log(2)
                except (ValueError, ZeroDivisionError):
                    dimen = 1.0
            else:
                dimen = 1.0

            alpha = math.exp(-4.6 * (dimen - 1))
            alpha = max(min(alpha, 1.0), 0.01)

            prev_smoothed = (
                frama_smoothed[len(frama_smoothed) - 1] if frama_smoothed else current_price
            )
            raw_val = alpha * current_price + (1 - alpha) * prev_smoothed

            if debug and i >= len(close) - 5:
                debug_info.append(
                    {
                        "index": i,
                        "bar_index": i,
                        "price": current_price,
                        "n1": n1,
                        "n2": n2,
                        "n3": n3,
                        "dimen": dimen,
                        "alpha": alpha,
                        "frama_raw": raw_val,
                        "prev_smoothed": prev_smoothed,
                    }
                )

        frama_raw.append(raw_val)

        # determine smoothing input (Pine uses price for early bars)
        smooth_input = current_price if i < frama_length + 1 else raw_val

        smooth_window.append(smooth_input)
        if len(smooth_window) > smoothing:
            # keep only the last `smoothing` items
            smooth_window.pop(0)

        smoothed = float(np.mean(smooth_window)) if smooth_window else current_price
        frama_smoothed.append(smoothed)

    frama_raw_series = pd.Series(frama_raw, index=close.index)
    # pre_smooth matches Pine: for early bars use price, otherwise the raw FRAMA
    pre_smooth_list = [
        price_values[i] if i < frama_length + 1 else frama_raw[i] for i in range(len(close))
    ]
    pre_smooth = pd.Series(pre_smooth_list, index=close.index)
    frama_final = pd.Series(frama_smoothed, index=close.index)

    upper_band = frama_final + volatility * distance
    lower_band = frama_final - volatility * distance

    if signals_mode == "average volume":
        signal_values = volume_series.rolling(window=10).mean()
    else:
        signal_values = close

    hlc3 = (high + low + close) / 3

    break_up = (hlc3 > upper_band) & (hlc3.shift(1) <= upper_band.shift(1))
    break_down = (hlc3 < lower_band) & (hlc3.shift(1) >= lower_band.shift(1))

    close_cross_frama = ((close > frama_final) & (close.shift(1) <= frama_final.shift(1))) | (
        (close < frama_final) & (close.shift(1) >= frama_final.shift(1))
    )

    color_state_values = np.full(len(close), "neutral", dtype=object)
    close_cross_frama_values = close_cross_frama.to_numpy()
    break_up_values = break_up.to_numpy()
    break_down_values = break_down.to_numpy()
    for i in range(len(close)):
        if i == 0:
            continue

        color_state_values[i] = color_state_values[i - 1]

        if close_cross_frama_values[i]:
            color_state_values[i] = "neutral"
        if break_up_values[i]:
            color_state_values[i] = "up"
        elif break_down_values[i]:
            color_state_values[i] = "down"

    color_state = pd.Series(color_state_values, index=close.index, dtype="object")

    signal_up_values = np.zeros(len(close), dtype=int)
    signal_down_values = np.zeros(len(close), dtype=int)
    signal_up_value_values = np.full(len(close), np.nan, dtype=float)
    signal_down_value_values = np.full(len(close), np.nan, dtype=float)

    count_up = 0
    count_down = 0
    signal_array = signal_values.to_numpy()
    for i in range(len(close)):
        if break_up_values[i]:
            count_down = 0
            count_up += 1
            if count_up == 1:
                signal_up_values[i] = 1
                signal_up_value_values[i] = signal_array[i]
        if break_down_values[i]:
            count_up = 0
            count_down += 1
            if count_down == 1:
                signal_down_values[i] = 1
                signal_down_value_values[i] = signal_array[i]

    signal_up = pd.Series(signal_up_values, index=close.index)
    signal_down = pd.Series(signal_down_values, index=close.index)
    signal_up_value = pd.Series(signal_up_value_values, index=close.index)
    signal_down_value = pd.Series(signal_down_value_values, index=close.index)

    if debug:
        print("=== FRAMA Channel Debug Information ===")
        print(f"Length (N): {frama_length}")
        print(f"Distance: {distance}")
        print(f"Volatility Period: {volatility_period}")
        print(f"Smoothing: {smoothing}")
        print(f"Signals Data: {signals_data}")
        print("\nLast few FRAMA calculations:")
        for info in debug_info:
            print(
                f"Bar Index {info['bar_index']}: Price={info['price']:.2f}, "
                f"N1={info['n1']:.6f}, N2={info['n2']:.6f}, N3={info['n3']:.6f}, "
                f"Dimen={info['dimen']:.6f}, Alpha={info['alpha']:.6f}, "
                f"FRAMA Raw={info['frama_raw']:.2f}"
            )
        print("\nFinal FRAMA values (last 5):")
        for i in range(max(0, len(frama_final) - 5), len(frama_final)):
            print(
                f"Index {i}: Raw FRAMA={frama_raw_series.iloc[i]:.2f}, "
                f"Final FRAMA={frama_final.iloc[i]:.2f}"
            )

    result_data = {
        "frama": frama_final,
        "frama_upper": upper_band,
        "frama_lower": lower_band,
        "frama_volatility": volatility,
        "frama_breakout_up": break_up.astype(int),
        "frama_breakout_down": break_down.astype(int),
        "frama_signal_up": signal_up,
        "frama_signal_down": signal_down,
        "frama_signal_up_value": signal_up_value,
        "frama_signal_down_value": signal_down_value,
        "frama_color": color_state,
        "frama_raw": frama_raw_series,
        "frama_pre_smooth": pre_smooth,
        "hlc3": hlc3,
        "close_cross_frama": close_cross_frama.astype(int),
    }

    if color_candles:
        result_data["candle_color"] = color_state

    result = pd.DataFrame(result_data, index=close.index)

    string_columns = ["frama_color"]
    if color_candles:
        string_columns.append("candle_color")

    if prefix:
        result = result.add_prefix(f"{prefix}_")
        string_columns = [f"{prefix}_{name}" for name in string_columns]

    result = finalize_dataframe(
        result,
        offset=offset,
        fillna=fillna,
        string_columns=string_columns,
    )
    return result


frama_channel.__doc__ = """
Name:
    FRAMA Channel

Description:
    The FRAMA Channel is a trend-following indicator that utilizes the Fractal Adaptive
        Moving Average (FRAMA) to create a dynamic channel around the price. The indicator
        helps identify uptrends, downtrends, and ranging markets by examining the relationship
        between the price and the channel's boundaries.

        Key Features:
        - Dynamic FRAMA Channel with adaptive sensitivity based on market fractal dimension
        - Trend change signals with arrows showing price or average volume
        - Ranging market detection when price stays within channel bounds
        - Color-coded candles and channel bands for visual trend identification
        - Customizable display of price or average volume at trend change points
        The indicator adapts to market conditions:
        - In trending markets: Less sensitive to reduce noise
        - In ranging markets: More sensitive to capture price movements
        - Neutral detection: When price crosses the FRAMA line without band breakout

        Based on BigBeluga's FRAMA Channel indicator for TradingView
        https://www.tradingview.com/script/frama-channel-bigbeluga/
        The core idea uses the fractal nature of markets to adapt to different conditions.
        When price crosses upper/lower bands, it signals trend shifts. If price remains
        within the channel, the market is likely in a ranging phase with low momentum.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.frama_channel. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    base_length = int(length) if length > 0 else 26
    frama_length = base_length if base_length % 2 == 0 else base_length + 1
    distance = float(distance)
    volatility_period = max(int(volatility_period), 1)
    smoothing = max(int(smoothing), 1)
    min_period = max(frama_length, volatility_period)
    signals_mode = (signals_data or 'Price').strip().lower()
    price = (high + low) / 2

Availability:
    Leading missing rows on the default reference input: 0
    (frama, frama_breakout_up, frama_breakout_down, frama_signal_up, frama_signal_down,
    frama_color, frama_raw, frama_pre_smooth, hlc3, close_cross_frama, candle_color); 199
    (frama_upper, frama_lower, frama_volatility); 227 (frama_signal_up_value); 1200
    (frama_signal_down_value).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 26.
    - distance (float): Used in volatility * distance. Default is 1.5.
    - volatility_period (int): VOLATILITY window in bars. Default is 200.
    - smoothing (int): Used in max(int(smoothing), 1). Default is 5.
    - color_candles (bool): Enable the color candles option when true. Default is True.
    - signals_data (str): Used in (signals_data or 'Price').strip(). Default is 'Price'.
    - volume (pandas.Series | None): Traded volume. Default is None.
    - debug (bool): Enable the debug option when true. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``frama``, ``frama_upper``, ``frama_lower``, ``frama_volatility``, ``frama_breakout_up``, ``frama_breakout_down``, ``frama_signal_up``, ``frama_signal_down``, ``frama_signal_up_value``, ``frama_signal_down_value``, ``frama_color``, ``frama_raw``, ``frama_pre_smooth``, ``hlc3``, ``close_cross_frama``, ``candle_color``.

Column meaning + practical usage:
    frama:
        Calculation in local variables: pd.Series(frama_smoothed, index=close.index)
    frama_upper:
        Upper boundary. Compare the input with this level to identify excursions above the band.
    frama_lower:
        Lower boundary. Compare the input with this level to identify excursions below the band.
    frama_volatility:
        Calculation in local variables: (high - low).rolling(window=volatility_period).mean()
    frama_breakout_up:
        One when (hlc3 > upper_band) & (hlc3.shift(1) <= upper_band.shift(1)), otherwise zero.
    frama_breakout_down:
        One when (hlc3 < lower_band) & (hlc3.shift(1) >= lower_band.shift(1)), otherwise zero.
    frama_signal_up:
        Calculation in local variables: pd.Series(signal_up_values, index=close.index)
    frama_signal_down:
        Calculation in local variables: pd.Series(signal_down_values, index=close.index)
    frama_signal_up_value:
        Calculation in local variables: pd.Series(signal_up_value_values, index=close.index)
    frama_signal_down_value:
        Calculation in local variables: pd.Series(signal_down_value_values, index=close.index)
    frama_color:
        Calculation in local variables: pd.Series(color_state_values, index=close.index,
        dtype='object')
    frama_raw:
        frama raw (FRAMA Channel). Access this field with result['frama_raw'].
    frama_pre_smooth:
        Calculation in local variables: pd.Series(pre_smooth_list, index=close.index)
    hlc3:
        Calculation in local variables: (high + low + close) / 3
    close_cross_frama:
        One when (close > frama_final) & (close.shift(1) <= frama_final.shift(1)) | (close <
        frama_final) & (close.shift(1) >= frama_final.shift(1)), otherwise zero.
    candle_color:
        candle color (FRAMA Channel). Access this field with result['candle_color'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['frama', 'frama_upper', 'frama_lower', 'frama_volatility', 'frama_breakout_up', 'frama_breakout_down', 'frama_signal_up', 'frama_signal_down', 'frama_signal_up_value', 'frama_signal_down_value', 'frama_color', 'frama_raw', 'frama_pre_smooth', 'hlc3', 'close_cross_frama', 'candle_color']
    df[columns] = bta.frama_channel(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.frama_channel(df['high'], df['low'], df['close'])
    df['custom_frama'] = result['frama']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.frama_channel(df['high'], df['low'], df['close']).add_prefix('frama_channel_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'frama_upper', 'frama_lower']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.frama_channel()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("frama_channel", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.tradingview.com/script/frama-channel-bigbeluga/
"""


def test():
    """
    Test function for the frama_channel indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the frama_channel indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["frama_channel"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
