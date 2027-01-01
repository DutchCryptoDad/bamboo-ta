"""Bamboo TA calculations for moving average shift."""

# -*- coding: utf-8 -*-
# moving_average_shift.py
import numpy as np
import pandas as pd
from bamboo_ta._rolling import _rolling_wma
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def moving_average_shift(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    *,
    source: pd.Series | None = None,
    volume: pd.Series | None = None,
    ma_type: str = "SMA",
    length: int = 40,
    offset_mode: str = "Percent",
    offset_percent: float = 10.0,
    offset_direction: str = "Down",
    atr_length: int = 14,
    atr_multiplier: float = 1.0,
    oscillator_length: int = 15,
    oscillator_threshold: float = 0.5,
    enable_oscillator: bool = True,
    enable_offset: bool = True,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Moving Average Shift [ChartPrime]."""
    ma_type = (ma_type or "SMA").upper()
    offset_mode = (offset_mode or "Percent").capitalize()
    offset_direction = (offset_direction or "Down").capitalize()
    length = max(int(length), 1)
    atr_length = max(int(atr_length), 1)
    oscillator_length = max(int(oscillator_length), 1)
    offset = get_offset(offset)

    max_window = max(length, atr_length, oscillator_length, 1000)
    high = verify_series(high, max_window)
    low = verify_series(low, max_window)
    close = verify_series(close, max_window)
    if high is None or low is None or close is None:
        return None

    if source is None:
        src = (high + low) / 2
    else:
        src = verify_series(source, max_window)
        if src is None:
            # If source is invalid (e.g., string or wrong type), default to hl2
            src = (high + low) / 2

    def calculate_ma(series: pd.Series, period: int) -> pd.Series:
        if ma_type == "SMA":
            return series.rolling(window=period).mean()
        if ma_type == "EMA":
            return series.ewm(span=period, adjust=False).mean()
        if ma_type in {"SMMA", "RMA"}:
            alpha = 1.0 / period
            return series.ewm(alpha=alpha, adjust=False).mean()
        if ma_type == "WMA":
            return _rolling_wma(series, period)
        if ma_type == "VWMA":
            if volume is None:
                raise ValueError("volume Series is required for VWMA")
            vol = verify_series(volume, max_window)
            if vol is None:
                raise ValueError("volume Series is invalid for VWMA")
            numerator = (series * vol).rolling(window=period).sum()
            denominator = vol.rolling(window=period).sum()
            return numerator / denominator
        raise ValueError(f"Unsupported MA type: {ma_type}")

    base_ma = calculate_ma(src, length)
    ma_offset = base_ma.copy()

    if enable_offset:
        if offset_mode == "Percent":
            raw_offset = base_ma * (offset_percent / 100.0)
        elif offset_mode == "Atr" or offset_mode == "ATR":
            high_low = high - low
            high_close = (high - close.shift()).abs()
            low_close = (low - close.shift()).abs()
            true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
            atr = true_range.rolling(window=atr_length).mean()
            raw_offset = atr * atr_multiplier
        else:
            raise ValueError(f"Unsupported offset mode: {offset_mode}")

        signed_offset = -raw_offset if offset_direction == "Down" else raw_offset
        ma_offset = base_ma + signed_offset

    columns = {
        "ma_histogram": base_ma,
        "ma_offset": ma_offset,
    }

    if enable_oscillator:
        diff = src - base_ma
        window_size = min(1000, len(diff))
        percentile_99 = diff.rolling(window=window_size, min_periods=1).quantile(0.99)
        percentile_99 = percentile_99.replace(0, np.nan)
        normalized_diff = diff / percentile_99
        rate_of_change = normalized_diff.diff(oscillator_length)

        def hull_ma(series: pd.Series, period: int) -> pd.Series:
            half_period = max(int(period / 2), 1)
            sqrt_period = max(int(np.sqrt(period)), 1)

            wma_half = _rolling_wma(series, half_period)
            wma_full = _rolling_wma(series, period)
            return _rolling_wma(2 * wma_half - wma_full, sqrt_period)

        oscillator = hull_ma(rate_of_change, 10)
        columns["oscillator"] = oscillator

        crossover_up = (oscillator > oscillator.shift(2)) & (oscillator < -oscillator_threshold)
        crossunder_down = (oscillator < oscillator.shift(2)) & (oscillator > oscillator_threshold)
        columns["signal_up"] = crossover_up
        columns["signal_down"] = crossunder_down
    else:
        columns["oscillator"] = pd.Series(0.0, index=close.index)
        columns["signal_up"] = pd.Series(False, index=close.index)
        columns["signal_down"] = pd.Series(False, index=close.index)

    trend_up = src >= base_ma
    columns["trend_up"] = trend_up
    trend_change = trend_up != trend_up.shift(1)
    columns["trend_flip_up"] = trend_change & trend_up
    columns["trend_flip_down"] = trend_change & (~trend_up)

    ordered_cols = [
        "ma_histogram",
        "ma_offset",
        "trend_up",
        "oscillator",
        "signal_up",
        "signal_down",
        "trend_flip_up",
        "trend_flip_down",
    ]
    result = pd.DataFrame({col: columns[col] for col in ordered_cols}, index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


moving_average_shift.__doc__ = """
Name:
    Moving Average Shift [ChartPrime]

Description:
    A trend-following indicator that combines a customizable moving average with a
        percentile-normalized oscillator to identify trend shifts and trading opportunities.
        The indicator calculates a moving average on a custom price source (default: HL2 = (High + Low) / 2)
        and generates an oscillator by normalizing the difference between source and MA by the 99th percentile,
        then applying Hull Moving Average smoothing. The oscillator provides additional signals for entries
        and exits based on threshold crossovers and trend flips.

        Key Features:
        - Multiple MA types: SMA, EMA, SMMA (RMA), WMA, and VWMA
        - Flexible offset modes: Percent-based or ATR-based dynamic bands
        - Percentile-normalized oscillator for consistent signal generation across different assets
        - Trend detection: Identifies when price is above or below the moving average
        - Trend flip signals: Detects bullish and bearish transitions
        - Oscillator signals: Crossover/crossunder signals based on threshold comparisons
        Interpretation:
        - ma_histogram: The calculated moving average (overlay on price chart)
        - ma_offset: Dynamic offset band for breakout identification
        - trend_up: Boolean indicating if price is above MA (True = uptrend, False = downtrend)
        - oscillator: Normalized momentum oscillator (-100 to 100 range approximately)
        - signal_up: Bullish signal when oscillator crosses above oscillator[2] while below -threshold - The Diamond on the TV chart below the candles.
        - signal_down: Bearish signal when oscillator crosses below oscillator[2] while above threshold - The Diamond on the TV chart above the candles.
        - trend_flip_up: Trend transition from down to up - relates to trend_up changing from False to True
        - trend_flip_down: Trend transition from up to down - relates to trend_up changing from True to False

Sources:
    Bamboo TA implementation in bamboo_ta.trend.moving_average_shift. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    ma_type = (ma_type or 'SMA').upper()
    offset_mode = (offset_mode or 'Percent').capitalize()
    offset_direction = (offset_direction or 'Down').capitalize()
    atr_length = max(int(atr_length), 1)
    oscillator_length = max(int(oscillator_length), 1)
    max_window = max(length, atr_length, oscillator_length, 1000)
    src = (high + low) / 2
    src = (high + low) / 2

Availability:
    Leading missing rows on the default reference input: 39
    (ma_histogram, ma_offset); 0 (trend_up, signal_up, signal_down, trend_flip_up,
    trend_flip_down); 65 (oscillator).

Interpretation:
    Read ma_histogram alongside ma_offset on the same row. The individual fields are described
    below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - source (pandas.Series | None): Input source or source selector. Default is None.
    - volume (pandas.Series | None): Traded volume. Default is None.
    - ma_type (str): Type of moving average used for smoothing. Default is 'SMA'.
    - length (int): Primary lookback length. Default is 40.
    - offset_mode (str): Used in offset_mode == 'Atr'. Default is 'Percent'.
    - offset_percent (float): Used in offset_percent / 100.0. Default is 10.0.
    - offset_direction (str): Used in offset_direction == 'Down'. Default is 'Down'.
    - atr_length (int): Window for average true range in bars. Default is 14.
    - atr_multiplier (float): Distance in multiples of average true range. Default is 1.0.
    - oscillator_length (int): OSCILLATOR window in bars. Default is 15.
    - oscillator_threshold (float): Used in oscillator > oscillator_threshold. Default is 0.5.
    - enable_oscillator (bool): Enable the enable oscillator option when true. Default is True.
    - enable_offset (bool): Enable the enable offset option when true. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ma_histogram``, ``ma_offset``, ``trend_up``, ``oscillator``, ``signal_up``, ``signal_down``, ``trend_flip_up``, ``trend_flip_down``.

Column meaning + practical usage:
    ma_histogram:
        Calculation in local variables: calculate_ma(src, length)
    ma_offset:
        ma offset (Moving Average Shift [ChartPrime]). Access this field with
        result['ma_offset'].
    trend_up:
        Calculation in local variables: src >= base_ma
    oscillator:
        Calculation in local variables: hull_ma(rate_of_change, 10)
    signal_up:
        signal up (Moving Average Shift [ChartPrime]). Access this field with
        result['signal_up'].
    signal_down:
        signal down (Moving Average Shift [ChartPrime]). Access this field with
        result['signal_down'].
    trend_flip_up:
        trend flip up (Moving Average Shift [ChartPrime]). Access this field with
        result['trend_flip_up'].
    trend_flip_down:
        trend flip down (Moving Average Shift [ChartPrime]). Access this field with
        result['trend_flip_down'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ma_histogram', 'ma_offset', 'trend_up', 'oscillator', 'signal_up', 'signal_down', 'trend_flip_up', 'trend_flip_down']
    df[columns] = bta.moving_average_shift(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.moving_average_shift(df['high'], df['low'], df['close'])
    df['custom_ma_histogram'] = result['ma_histogram']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.moving_average_shift(df['high'], df['low'], df['close']).add_prefix('moving_average_shift_')
    df = df.join(result)

    # Practical usage: select rows where trend_up is active
    signals = df.loc[df['trend_up'].fillna(False)]

    # Method 4: Call through the pandas accessor
    result = df.bta.moving_average_shift()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("moving_average_shift", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    - ChartPrime Moving Average Shift indicator
        - Hull Moving Average: https://en.wikipedia.org/wiki/Hull_moving_average
        - Percentile-based normalization: Common in statistical signal processing
"""


def test():
    """Test function for the moving_average_shift indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["moving_average_shift"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
