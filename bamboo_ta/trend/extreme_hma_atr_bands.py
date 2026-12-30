"""Bamboo TA calculations for extreme hma atr bands."""

# -*- coding: utf-8 -*-
# extreme_hma_atr_bands.py

import math
import numpy as np
import pandas as pd

from bamboo_ta.utils import calculate_rma, finalize_dataframe, get_offset, verify_series


def _round_half_up(value: float) -> int:
    """Pine-like round for non-negative values."""
    return int(math.floor(value + 0.5))


def _fmt(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def extreme_hma_atr_bands(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    source_series: pd.Series | None = None,
    length: int = 33,
    atr_length: int = 30,
    atr_multiplier: float = 0.7,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Extreme HMA ATR Bands."""
    length = max(int(length), 1)
    atr_length = max(int(atr_length), 1)
    atr_multiplier = float(atr_multiplier)
    offset = get_offset(offset)

    min_period = max(length, atr_length) + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)

    if high is None or low is None or close is None:
        return None

    if source_series is None:
        source_series = close
    else:
        source_series = verify_series(source_series, min_period)
        if source_series is None:
            return None

    sqrt_len = max(_round_half_up(math.sqrt(length)), 1)
    half_len = max(_round_half_up(length / 2.0), 1)

    hma_seed = source_series.ewm(span=sqrt_len, adjust=False).mean()

    h = hma_seed.rolling(window=length, min_periods=1).max()
    low_price_value = hma_seed.rolling(window=length, min_periods=1).min()

    hh = h.rolling(window=half_len, min_periods=1).min()
    ll = low_price_value.rolling(window=half_len, min_periods=1).max()

    # Preserved from source script even though not used in final formulas.
    hhh = hh.rolling(window=sqrt_len, min_periods=1).min()
    lll = ll.rolling(window=sqrt_len, min_periods=1).max()

    mid = (hh + ll) / 2.0

    prev_close = close.shift(1)
    tr = pd.concat(
        [
            (high - low),
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr = calculate_rma(tr, atr_length) * atr_multiplier

    upper = mid + atr
    lower = mid - atr

    src_arr = source_series.to_numpy(dtype=float)
    upper_arr = upper.to_numpy(dtype=float)
    lower_arr = lower.to_numpy(dtype=float)

    trend = np.zeros(len(source_series), dtype=float)
    long_cond = np.zeros(len(source_series), dtype=int)
    short_cond = np.zeros(len(source_series), dtype=int)

    current_trend = 0.0
    for i in range(len(source_series)):
        l_cond = src_arr[i] > upper_arr[i] if not np.isnan(upper_arr[i]) else False
        s_cond = src_arr[i] < lower_arr[i] if not np.isnan(lower_arr[i]) else False

        if l_cond:
            current_trend = 1.0
        if s_cond:
            current_trend = -1.0

        trend[i] = current_trend
        long_cond[i] = int(l_cond)
        short_cond[i] = int(s_cond)

    trend_changed = pd.Series(trend, index=close.index).diff().ne(0).fillna(False).astype(int)

    suffix = f"{length}_{atr_length}_{_fmt(atr_multiplier)}"

    result = pd.DataFrame(
        {
            f"ehab_upper_{suffix}": upper,
            f"ehab_mid_{suffix}": mid,
            f"ehab_lower_{suffix}": lower,
            f"ehab_trend_{suffix}": pd.Series(trend, index=close.index, dtype=float),
            f"ehab_long_{suffix}": pd.Series(long_cond, index=close.index, dtype=int),
            f"ehab_short_{suffix}": pd.Series(short_cond, index=close.index, dtype=int),
            f"ehab_trend_changed_{suffix}": trend_changed.astype(int),
            f"ehab_atr_{suffix}": atr,
            f"ehab_hhh_{suffix}": hhh,
            f"ehab_lll_{suffix}": lll,
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    return finalize_dataframe(result, offset=offset, fillna=fillna)


extreme_hma_atr_bands.__doc__ = """
Name:
    Extreme HMA ATR Bands

Description:
    Pine Script conversion of "Extreme HMA ATR Bands" by MisinkoMaster.
        The indicator builds adaptive channel bands from a transformed source series
        and ATR width, then tracks a persistent trend state based on source breakouts
        above/below the channel.

        Key Features:
        - Ema-based source smoothing with nested highest/lowest envelope transforms
        - ATR (Wilder RMA) channel expansion around midline
        - Persistent trend state (1 bullish, -1 bearish, 0 neutral warm-up)
        - Breakout conditions and trend-change markers

        Based on TradingView script:
        "Extreme HMA ATR Bands"

Sources:
    Bamboo TA implementation in bamboo_ta.trend.extreme_hma_atr_bands. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    atr_length = max(int(atr_length), 1)
    atr_multiplier = float(atr_multiplier)
    min_period = max(length, atr_length) + 1
    sqrt_len = max(_round_half_up(math.sqrt(length)), 1)
    half_len = max(_round_half_up(length / 2.0), 1)
    hma_seed = source_series.ewm(span=sqrt_len, adjust=False).mean()
    h = hma_seed.rolling(window=length, min_periods=1).max()
    l = hma_seed.rolling(window=length, min_periods=1).min()

Availability:
    Leading missing rows on the default reference input: 29
    (ehab_upper_33_30_0.7, ehab_lower_33_30_0.7, ehab_atr_33_30_0.7); 0 (ehab_mid_33_30_0.7,
    ehab_trend_33_30_0.7, ehab_long_33_30_0.7, ehab_short_33_30_0.7,
    ehab_trend_changed_33_30_0.7, ehab_hhh_33_30_0.7, ehab_lll_33_30_0.7).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - source_series (pandas.Series | None): Used in range(len(source_series)). Default is None.
    - length (int): Primary lookback length. Default is 33.
    - atr_length (int): Window for average true range in bars. Default is 30.
    - atr_multiplier (float): Distance in multiples of average true range. Default is 0.7.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ehab_upper_33_30_0.7``, ``ehab_mid_33_30_0.7``, ``ehab_lower_33_30_0.7``, ``ehab_trend_33_30_0.7``, ``ehab_long_33_30_0.7``, ``ehab_short_33_30_0.7``, ``ehab_trend_changed_33_30_0.7``, ``ehab_atr_33_30_0.7``, ``ehab_hhh_33_30_0.7``, ``ehab_lll_33_30_0.7``.

Column meaning + practical usage:
    ehab_upper_33_30_0.7:
        Upper boundary. Compare the input with this level to identify excursions above the band.
    ehab_mid_33_30_0.7:
        Central reference line for measuring displacement within the channel.
    ehab_lower_33_30_0.7:
        Lower boundary. Compare the input with this level to identify excursions below the band.
    ehab_trend_33_30_0.7:
        ehab trend (Extreme HMA ATR Bands). Access this field with
        result['ehab_trend_33_30_0.7'].
    ehab_long_33_30_0.7:
        ehab long (Extreme HMA ATR Bands). Access this field with result['ehab_long_33_30_0.7'].
    ehab_short_33_30_0.7:
        ehab short (Extreme HMA ATR Bands). Access this field with
        result['ehab_short_33_30_0.7'].
    ehab_trend_changed_33_30_0.7:
        ehab trend changed (Extreme HMA ATR Bands). Access this field with
        result['ehab_trend_changed_33_30_0.7'].
    ehab_atr_33_30_0.7:
        Average true range in price units. Use it as a volatility scale.
    ehab_hhh_33_30_0.7:
        ehab hhh (Extreme HMA ATR Bands). Access this field with result['ehab_hhh_33_30_0.7'].
    ehab_lll_33_30_0.7:
        ehab lll (Extreme HMA ATR Bands). Access this field with result['ehab_lll_33_30_0.7'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ehab_upper_33_30_0.7', 'ehab_mid_33_30_0.7', 'ehab_lower_33_30_0.7', 'ehab_trend_33_30_0.7', 'ehab_long_33_30_0.7', 'ehab_short_33_30_0.7', 'ehab_trend_changed_33_30_0.7', 'ehab_atr_33_30_0.7', 'ehab_hhh_33_30_0.7', 'ehab_lll_33_30_0.7']
    df[columns] = bta.extreme_hma_atr_bands(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.extreme_hma_atr_bands(df['high'], df['low'], df['close'])
    df['custom_ehab_upper_33_30_0.7'] = result['ehab_upper_33_30_0.7']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.extreme_hma_atr_bands(df['high'], df['low'], df['close']).add_prefix('extreme_hma_atr_bands_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'ehab_upper_33_30_0.7', 'ehab_lower_33_30_0.7']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.extreme_hma_atr_bands()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("extreme_hma_atr_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["extreme_hma_atr_bands"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
