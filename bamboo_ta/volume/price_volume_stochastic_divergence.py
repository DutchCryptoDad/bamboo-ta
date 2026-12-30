"""Bamboo TA calculations for price volume stochastic divergence."""

# -*- coding: utf-8 -*-
# price_volume_stochastic_divergence.py

import numpy as np
import pandas as pd
from bamboo_ta._rolling import _rolling_reduce
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_ema,
    calculate_sma,
    finalize_dataframe,
)


def _percentrank(series: pd.Series, length: int) -> pd.Series:
    """
    Pine Script ta.percentrank() equivalent.

    Returns the percentage (0-100) of the previous `length` values that are
    strictly less than the current value.  Matches Pine's rolling-window semantics:
      percentrank(source, length) = 100 * count(source[1..length] < source[0]) / length
    """

    def rank(rows: np.ndarray) -> np.ndarray:
        past = rows[:, :-1]
        return 100.0 * (past < rows[:, -1:]).sum(axis=1) / length

    return _rolling_reduce(series, length + 1, rank)


def price_volume_stochastic_divergence(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    cvd_period: int = 14,
    ema1: int = 27,
    ema2: int = 108,
    smooth_k: int = 3,
    stoch_len: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Price and Volume Stochastic Divergence [MW]."""

    # ------------------------------------------------------------------ #
    # Validation
    # ------------------------------------------------------------------ #
    min_period = max(cvd_period, ema2, stoch_len) + smooth_k + 5
    open_ = verify_series(open_, min_period)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if any(s is None for s in (open_, high, low, close, volume)):
        return None

    # Align index, work on plain integer-indexed copies for safety
    idx = close.index
    open_ = open_.reset_index(drop=True)
    high = high.reset_index(drop=True)
    low = low.reset_index(drop=True)
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)

    # ------------------------------------------------------------------ #
    # Cumulative Volume Delta (CVD)
    # ------------------------------------------------------------------ #
    upper_wick = np.where(close > open_, high - close, high - open_)
    lower_wick = np.where(close > open_, open_ - low, close - low)
    spread = (high - low).values

    # Guard division-by-zero for doji candles (spread == 0)
    spread_safe = np.where(spread == 0, np.nan, spread)

    pct_upper = upper_wick / spread_safe
    pct_lower = lower_wick / spread_safe
    body_len = spread_safe - (upper_wick + lower_wick)
    pct_body = body_len / spread_safe

    half_wick = (pct_upper + pct_lower) / 2.0

    buying_volume = np.where(
        close > open_,
        (pct_body + half_wick) * volume,
        half_wick * volume,
    )
    selling_volume = np.where(
        close < open_,
        (pct_body + half_wick) * volume,
        half_wick * volume,
    )

    buying_ema = calculate_ema(pd.Series(buying_volume, index=close.index), span=cvd_period)
    selling_ema = calculate_ema(pd.Series(selling_volume, index=close.index), span=cvd_period)
    cvd = buying_ema - selling_ema

    # ------------------------------------------------------------------ #
    # Three Stochastic lines
    # ------------------------------------------------------------------ #
    # 1) Stochastic EMA Delta
    ema_delta = calculate_ema(close, span=ema1) - calculate_ema(close, span=ema2)
    ema_delta_rank = _percentrank(ema_delta, stoch_len)
    ema_delta_k = calculate_sma(ema_delta_rank, window=smooth_k)

    # 2) Stochastic EMA
    ema_line = calculate_ema(close, span=ema1)
    ema_rank = _percentrank(ema_line, stoch_len)
    ema_k = calculate_sma(ema_rank, window=smooth_k)

    # 3) Stochastic CVD EMA
    cvd_ema = calculate_ema(cvd, span=cvd_period)
    cvd_rank = _percentrank(cvd_ema, stoch_len)
    cvd_k = calculate_sma(cvd_rank, window=smooth_k)

    # ------------------------------------------------------------------ #
    # Signals  (mirror Pine ta.rising / ta.falling semantics)
    # ------------------------------------------------------------------ #
    # ta.rising(x, 1)  => x > x[1]
    # ta.falling(x, 1) => x < x[1]
    cvd_rising = cvd_k > cvd_k.shift(1)
    cvd_falling = cvd_k < cvd_k.shift(1)
    ema_rising = ema_k > ema_k.shift(1)
    ema_falling = ema_k < ema_k.shift(1)

    # Derive lagged rising/falling directly from raw values — avoids bool-shift NaN warnings
    # ta.rising(x,1)[1]  => x[1] > x[2]  (bar-1 was rising)
    # ta.rising(x,1)[2]  => x[2] > x[3]  (bar-2 was rising)
    cvd_rising_lag1 = cvd_k.shift(1) > cvd_k.shift(2)
    cvd_rising_lag2 = cvd_k.shift(2) > cvd_k.shift(3)
    cvd_falling_lag1 = cvd_k.shift(1) < cvd_k.shift(2)
    cvd_falling_lag2 = cvd_k.shift(2) < cvd_k.shift(3)

    bullish_signal = cvd_rising & ~cvd_rising_lag1 & (cvd_k.shift(1) == 0) & ~ema_falling

    bullish_resuming = (
        cvd_rising & (cvd_falling_lag1 | cvd_falling_lag2) & ~ema_falling & (ema_k == 100)
    )

    bearish_signal = cvd_falling & ~cvd_falling_lag1 & (cvd_k.shift(1) == 100) & ~ema_rising

    bearish_resuming = (
        cvd_falling & (cvd_rising_lag1 | cvd_rising_lag2) & ~ema_rising & (ema_k == 0)
    )

    # Restore original index
    for s in (
        ema_delta_k,
        ema_k,
        cvd_k,
        bullish_signal,
        bearish_signal,
        bullish_resuming,
        bearish_resuming,
    ):
        s.index = idx

    # ------------------------------------------------------------------ #
    # Build output DataFrame
    # ------------------------------------------------------------------ #
    p = f"{prefix}_" if prefix else ""
    columns = {
        f"{p}pvsd_ema_delta_k": ema_delta_k.values,
        f"{p}pvsd_ema_k": ema_k.values,
        f"{p}pvsd_cvd_k": cvd_k.values,
        f"{p}pvsd_bullish_signal": bullish_signal.values,
        f"{p}pvsd_bearish_signal": bearish_signal.values,
        f"{p}pvsd_bullish_resuming": bullish_resuming.values,
        f"{p}pvsd_bearish_resuming": bearish_resuming.values,
    }

    result = finalize_dataframe(
        pd.DataFrame(columns, index=idx),
        offset=offset,
        fillna=fillna,
    )

    return result


price_volume_stochastic_divergence.__doc__ = """
Name:
    Price and Volume Stochastic Divergence [MW]

Description:
    Compares percent-ranked stochastic transforms of an EMA delta, a price EMA,
    and estimated cumulative volume delta. Boolean columns identify new and
    resuming bullish or bearish divergence conditions. Oscillator columns range
    from 0 to 100 after sufficient warm-up data.

Sources:
    Bamboo TA implementation in bamboo_ta.volume.price_volume_stochastic_divergence. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(cvd_period, ema2, stoch_len) + smooth_k + 5
    open_ = open_.reset_index(drop=True)
    high = high.reset_index(drop=True)
    low = low.reset_index(drop=True)
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)
    upper_wick = np.where(close > open_, high - close, high - open_)
    lower_wick = np.where(close > open_, open_ - low, close - low)

Availability:
    Leading missing rows on the default reference input: 16
    (pvsd_ema_delta_k, pvsd_ema_k, pvsd_cvd_k); 0 (pvsd_bullish_signal, pvsd_bearish_signal,
    pvsd_bullish_resuming, pvsd_bearish_resuming).

Interpretation:
    Read pvsd_ema_delta_k alongside pvsd_ema_k on the same row. The individual fields are
    described below.

Parameters:
    - open_ (pd.Series): Opening prices.
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - close (pd.Series): Closing prices.
    - volume (pd.Series): Traded volume.
    - cvd_period (int): EMA length for estimated volume delta. Default is 14.
    - ema1 (int): Fast price EMA length. Default is 27.
    - ema2 (int): Slow price EMA length. Default is 108.
    - smooth_k (int): Percent-rank smoothing length. Default is 3.
    - stoch_len (int): Percent-rank lookback. Default is 14.
    - offset (int): Number of rows to shift all outputs. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive.
    - prefix (str): Optional prefix applied to every output column.

Returns:
    pd.DataFrame: Columns ``pvsd_ema_delta_k``, ``pvsd_ema_k``,
    ``pvsd_cvd_k``, ``pvsd_bullish_signal``, ``pvsd_bearish_signal``,
    ``pvsd_bullish_resuming``, and ``pvsd_bearish_resuming``. A supplied
    prefix is prepended to each name.

Column meaning + practical usage:
    pvsd_ema_delta_k:
        pvsd ema delta k (Price and Volume Stochastic Divergence [MW]). Access this field with
        result['pvsd_ema_delta_k'].
    pvsd_ema_k:
        pvsd ema k (Price and Volume Stochastic Divergence [MW]). Access this field with
        result['pvsd_ema_k'].
    pvsd_cvd_k:
        pvsd cvd k (Price and Volume Stochastic Divergence [MW]). Access this field with
        result['pvsd_cvd_k'].
    pvsd_bullish_signal:
        pvsd bullish signal (Price and Volume Stochastic Divergence [MW]). Access this field
        with result['pvsd_bullish_signal'].
    pvsd_bearish_signal:
        pvsd bearish signal (Price and Volume Stochastic Divergence [MW]). Access this field
        with result['pvsd_bearish_signal'].
    pvsd_bullish_resuming:
        pvsd bullish resuming (Price and Volume Stochastic Divergence [MW]). Access this field
        with result['pvsd_bullish_resuming'].
    pvsd_bearish_resuming:
        pvsd bearish resuming (Price and Volume Stochastic Divergence [MW]). Access this field
        with result['pvsd_bearish_resuming'].

Examples:
    import bamboo_ta as bta
    columns = [
        'pvsd_ema_delta_k', 'pvsd_ema_k', 'pvsd_cvd_k',
        'pvsd_bullish_signal', 'pvsd_bearish_signal',
        'pvsd_bullish_resuming', 'pvsd_bearish_resuming',
    ]

    # Method 1: Direct multi-column assignment
    columns = ['pvsd_ema_delta_k', 'pvsd_ema_k', 'pvsd_cvd_k', 'pvsd_bullish_signal', 'pvsd_bearish_signal', 'pvsd_bullish_resuming', 'pvsd_bearish_resuming']
    df[columns] = bta.price_volume_stochastic_divergence(
        df['open'], df['high'], df['low'], df['close'], df['volume']
    )

    # Method 2: Named result and individual column access
    result = bta.price_volume_stochastic_divergence(
        df['open'], df['high'], df['low'], df['close'], df['volume']
    )
    df['custom_pvsd_ema_delta_k'] = result['pvsd_ema_delta_k']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.price_volume_stochastic_divergence(
        df['open'], df['high'], df['low'], df['close'], df['volume']
    ).add_prefix('price_volume_stochastic_divergence_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.price_volume_stochastic_divergence()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: select rows where pvsd_bullish_signal is active
    signals = df.loc[df['pvsd_bullish_signal'].fillna(False)]

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("price_volume_stochastic_divergence", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific Pine Script port; see ``_percentrank`` and signal formulas in this module.
"""


def test():
    """Smoke-test using the built-in bamboo_ta test harness."""
    from bamboo_ta import test_indicator

    test_indicator(globals()["price_volume_stochastic_divergence"])


if __name__ == "__main__":
    test()
