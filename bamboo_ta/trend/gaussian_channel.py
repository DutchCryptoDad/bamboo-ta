"""Bamboo TA calculations for gaussian channel."""

# -*- coding: utf-8 -*-
# gaussian_channel.py
import math
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def gaussian_channel(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    *,
    open_series: pd.Series | None = None,
    source: str = "hlc3",
    poles: int = 4,
    period: int = 144,
    multiplier: float = 1.414,
    reduced_lag: bool = False,
    fast_response: bool = False,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Gaussian Channel."""
    poles = max(min(int(poles), 9), 1)
    period = max(int(period), 1)
    multiplier = float(multiplier)
    offset = get_offset(offset)

    min_period = period
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)

    if high is None or low is None or close is None:
        return None

    source = (source or "hlc3").lower()

    def select_source() -> pd.Series:
        if source == "hlc3":
            return (high + low + close) / 3
        if source == "close":
            return close
        if source == "open":
            if open_series is None:
                raise ValueError("open_ Series is required when source='open'")
            series = verify_series(open_series, min_period)
            if series is None:
                raise ValueError("open_ Series is invalid for gaussian_channel")
            return series
        if source == "hl2":
            return (high + low) / 2
        if source == "ohlc4":
            if open_series is None:
                raise ValueError("open_ Series is required when source='ohlc4'")
            series = verify_series(open_series, min_period)
            if series is None:
                raise ValueError("open_ Series is invalid for gaussian_channel")
            return (series + high + low + close) / 4
        if source in {"high", "low"}:
            series = high if source == "high" else low
            return series
        raise ValueError(f"Unsupported source '{source}' for gaussian_channel")

    src_data = select_source()

    tr1 = high - low
    prev_close = close.shift(1)
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    tr_data = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    tr_data.iloc[0] = tr1.iloc[0]

    asin_1 = math.asin(1.0)
    four_asin = 4 * asin_1
    beta = (1 - math.cos(four_asin / period)) / (math.pow(1.414, 2.0 / poles) - 1)
    alpha = -beta + math.sqrt(beta * beta + 2 * beta)

    lag = int((period - 1) / (2 * poles))
    if reduced_lag and lag > 0:
        src_processed = src_data + (src_data - src_data.shift(lag))
        tr_processed = tr_data + (tr_data - tr_data.shift(lag))
        src_processed.iloc[:lag] = src_data.iloc[:lag]
        tr_processed.iloc[:lag] = tr_data.iloc[:lag]
    else:
        src_processed = src_data.copy()
        tr_processed = tr_data.copy()

    def f_filt9x(a: float, series: pd.Series, order: int) -> pd.Series:
        x = 1 - a
        result = np.zeros(len(series))

        m2 = m3 = m4 = m5 = m6 = m7 = m8 = m9 = 0
        if order >= 2:
            m2 = {9: 36, 8: 28, 7: 21, 6: 15, 5: 10, 4: 6, 3: 3, 2: 1}.get(order, 0)
        if order >= 3:
            m3 = {9: 84, 8: 56, 7: 35, 6: 20, 5: 10, 4: 4, 3: 1}.get(order, 0)
        if order >= 4:
            m4 = {9: 126, 8: 70, 7: 35, 6: 15, 5: 5, 4: 1}.get(order, 0)
        if order >= 5:
            m5 = {9: 126, 8: 56, 7: 21, 6: 6, 5: 1}.get(order, 0)
        if order >= 6:
            m6 = {9: 84, 8: 28, 7: 7, 6: 1}.get(order, 0)
        if order >= 7:
            m7 = {9: 36, 8: 8, 7: 1}.get(order, 0)
        if order >= 8:
            m8 = {9: 9, 8: 1}.get(order, 0)
        if order == 9:
            m9 = 1

        series_values = series.to_numpy()
        for idx in range(len(series)):
            if pd.isna(series_values[idx]):
                result[idx] = 0.0
                continue

            total = (math.pow(a, order) * series_values[idx]) + (
                order * x * (result[idx - 1] if idx >= 1 else 0)
            )
            total -= m2 * math.pow(x, 2) * (result[idx - 2] if idx >= 2 else 0)
            total += m3 * math.pow(x, 3) * (result[idx - 3] if idx >= 3 else 0)
            total -= m4 * math.pow(x, 4) * (result[idx - 4] if idx >= 4 else 0)
            total += m5 * math.pow(x, 5) * (result[idx - 5] if idx >= 5 else 0)
            total -= m6 * math.pow(x, 6) * (result[idx - 6] if idx >= 6 else 0)
            total += m7 * math.pow(x, 7) * (result[idx - 7] if idx >= 7 else 0)
            total -= m8 * math.pow(x, 8) * (result[idx - 8] if idx >= 8 else 0)
            total += m9 * math.pow(x, 9) * (result[idx - 9] if idx >= 9 else 0)

            result[idx] = total

        return pd.Series(result, index=series.index)

    def pole_filter(a: float, series: pd.Series, order: int) -> tuple[pd.Series, pd.Series]:
        cache: dict[int, pd.Series] = {}

        def get_filter(k: int) -> pd.Series:
            if k not in cache:
                cache[k] = f_filt9x(a, series, k)
            return cache[k]

        fn = get_filter(order)
        f1 = get_filter(1)
        return fn, f1

    filt_n, filt_1 = pole_filter(alpha, src_processed, poles)
    filt = (filt_n + filt_1) / 2 if fast_response else filt_n

    filt_tr_n, filt_tr_1 = pole_filter(alpha, tr_processed, poles)
    filt_tr = (filt_tr_n + filt_tr_1) / 2 if fast_response else filt_tr_n

    upper_band = filt + multiplier * filt_tr
    lower_band = filt - multiplier * filt_tr

    filter_direction = pd.Series(0, index=close.index, dtype=int)
    bar_signal = pd.Series(0, index=close.index, dtype=int)

    filter_direction_values = filter_direction.to_numpy(copy=True)
    filt_values = filt.to_numpy()
    src_processed_values = src_processed.to_numpy()
    upper_band_values = upper_band.to_numpy()
    lower_band_values = lower_band.to_numpy()
    bar_signal_values = bar_signal.to_numpy(copy=True)
    for i in range(1, len(close)):
        filter_direction_values[i] = 1 if filt_values[i] >= filt_values[i - 1] else -1

        current_src = src_processed_values[i]
        prev_src = src_processed_values[i - 1]
        current_upper = upper_band_values[i]
        current_lower = lower_band_values[i]
        current_filt = filt_values[i]

        if current_src > prev_src and current_src > current_filt and current_src < current_upper:
            bar_signal_values[i] = 1
        elif current_src > prev_src and current_src >= current_upper:
            bar_signal_values[i] = 2
        elif current_src <= prev_src and current_src > current_filt:
            bar_signal_values[i] = 3
        elif current_src < prev_src and current_src < current_filt and current_src > current_lower:
            bar_signal_values[i] = -1
        elif current_src < prev_src and current_src <= current_lower:
            bar_signal_values[i] = -2
        elif current_src >= prev_src and current_src < current_filt:
            bar_signal_values[i] = -3
        else:
            bar_signal_values[i] = 0
    filter_direction.iloc[:] = filter_direction_values
    bar_signal.iloc[:] = bar_signal_values

    result = pd.DataFrame(index=close.index)
    result.loc[:, "gc_middle"] = filt
    result.loc[:, "gc_upper"] = upper_band
    result.loc[:, "gc_lower"] = lower_band
    result.loc[:, "gc_direction"] = filter_direction
    result.loc[:, "gc_bar_signal"] = bar_signal

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


gaussian_channel.__doc__ = """
Name:
    Gaussian Channel

Description:
    The Gaussian Channel is an experimental indicator utilizing the Ehlers Gaussian Filter
        technique combined with lag reduction techniques and true range to analyze trend activity.
        Gaussian filters are exponential moving averages applied multiple times.
        The indicator calculates beta and alpha based on the sampling period and number of poles
        specified. The data can be given a truncation option for reduced lag. Then the alpha
        and source values are used to calculate the filter and filtered true range of the dataset.
        Filtered true range with a specified multiplier is then added to and subtracted from the
        filter, generating a channel.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.gaussian_channel. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    poles = max(min(int(poles), 9), 1)
    multiplier = float(multiplier)
    source = (source or 'hlc3').lower()
    src_data = select_source()
    tr1 = high - low
    prev_close = close.shift(1)
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()

Availability:
    Leading missing rows on the default reference input: 0
    (gc_middle, gc_upper, gc_lower, gc_direction, gc_bar_signal).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - open_series (pandas.Series | None): Opening prices indexed by candle. Default is None.
    - source (str): Input source or source selector. Default is 'hlc3'.
    - poles (int): Used in 2 * poles. Default is 4.
    - period (int): Primary lookback period. Default is 144.
    - multiplier (float): Scale factor for the calculated distance. Default is 1.414.
    - reduced_lag (bool): Enable the reduced lag option when true. Default is False.
    - fast_response (bool): Enable the fast response option when true. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``gc_middle``, ``gc_upper``, ``gc_lower``, ``gc_direction``, ``gc_bar_signal``.

Column meaning + practical usage:
    gc_middle:
        Central reference line for measuring displacement within the channel.
    gc_upper:
        Upper boundary. Compare the input with this level to identify excursions above the band.
    gc_lower:
        Lower boundary. Compare the input with this level to identify excursions below the band.
    gc_direction:
        Direction state. Compare with the previous row to isolate transitions.
    gc_bar_signal:
        gc bar signal (Gaussian Channel). Access this field with result['gc_bar_signal'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['gc_middle', 'gc_upper', 'gc_lower', 'gc_direction', 'gc_bar_signal']
    df[columns] = bta.gaussian_channel(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.gaussian_channel(df['high'], df['low'], df['close'])
    df['custom_gc_middle'] = result['gc_middle']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.gaussian_channel(df['high'], df['low'], df['close']).add_prefix('gaussian_channel_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'gc_upper', 'gc_lower']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.gaussian_channel()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("gaussian_channel", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the gaussian_channel indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["gaussian_channel"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
