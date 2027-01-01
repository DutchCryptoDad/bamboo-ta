"""Bamboo TA calculations for double macd x."""

# -*- coding: utf-8 -*-
# double_macd_x.py
from __future__ import annotations

import pandas as pd
import numpy as np

from bamboo_ta.utils import verify_series, get_offset, finalize_dataframe


def double_macd_x(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    *,
    macd1_fast: int = 12,
    macd1_slow: int = 26,
    macd2_fast: int = 5,
    macd2_slow: int = 15,
    atlas_length: int = 20,
    atlas_mult: float = 2.0,
    atlas_ema_period: int = 120,
    chop_length: int = 14,
    chop_level: float = 50.0,
    div_lookback: int = 100,
    fractal_bars: int = 5,
    show_trend_entry: bool = True,
    show_counter_trend: bool = False,
    show_atlas_zone: bool = True,
    show_chop_zone: bool = True,
    show_regular_bullish_div: bool = True,
    show_regular_bearish_div: bool = True,
    show_hidden_bullish_div: bool = False,
    show_hidden_bearish_div: bool = False,
    show_div_labels: bool = True,  # Retained for compatibility (labels handled downstream)
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Double MACD X."""

    # ------------------------------------------------------------------
    # Input handling (DataFrame legacy support + Series-first API)
    # ------------------------------------------------------------------
    if not isinstance(fractal_bars, (int, np.integer)) or fractal_bars < 3 or fractal_bars % 2 == 0:
        raise ValueError("fractal_bars must be an odd integer of at least 3")
    radius = fractal_bars // 2
    min_period = max(
        macd1_slow,
        macd2_slow,
        atlas_length,
        chop_length,
        div_lookback,
        fractal_bars,
        2,
    )
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    df_work = pd.DataFrame({"high": high, "low": low, "close": close}).copy()

    # ------------------------------------------------------------------
    # MACD calculations
    # ------------------------------------------------------------------
    ema_12 = df_work["close"].ewm(span=macd1_fast, adjust=False).mean()
    ema_26 = df_work["close"].ewm(span=macd1_slow, adjust=False).mean()
    macd_1 = ema_12 - ema_26

    ema_5 = df_work["close"].ewm(span=macd2_fast, adjust=False).mean()
    ema_15 = df_work["close"].ewm(span=macd2_slow, adjust=False).mean()
    macd_2 = ema_5 - ema_15

    # ------------------------------------------------------------------
    # Atlas Mini
    # ------------------------------------------------------------------
    basis = df_work["close"].rolling(window=atlas_length).mean()
    dev = atlas_mult * df_work["close"].rolling(window=atlas_length).std(ddof=0)
    upper = basis + dev
    lower = basis - dev
    dbb = np.where(upper > 0, np.sqrt((upper - lower) / upper) * 20, 0)
    dbb = pd.Series(dbb, index=df_work.index)
    dbbmed = dbb.ewm(span=atlas_ema_period, adjust=False).mean()
    factor = dbbmed * 4 / 5
    atl = dbb - factor
    atlas_zone = pd.Series(np.where(atl <= 0, 1, 0), index=df_work.index)

    # ------------------------------------------------------------------
    # Choppiness Index
    # ------------------------------------------------------------------
    high_low = df_work["high"] - df_work["low"]
    high_close = (df_work["high"] - df_work["close"].shift()).abs()
    low_close = (df_work["low"] - df_work["close"].shift()).abs()
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    tr_sum = tr.rolling(window=chop_length).sum()

    prev_close = df_work["close"].shift(1)
    lower_bound = pd.Series(
        np.where(df_work["low"] <= prev_close, df_work["low"], prev_close),
        index=df_work.index,
    )
    upper_bound = pd.Series(
        np.where(df_work["high"] >= prev_close, df_work["high"], prev_close),
        index=df_work.index,
    )
    ltl = lower_bound.rolling(window=chop_length).min()
    hth = upper_bound.rolling(window=chop_length).max()
    height = hth - ltl

    chop = pd.Series(index=df_work.index, dtype=float)
    mask = (tr_sum > 0) & (height > 0)
    chop.loc[mask] = 100 * (np.log10(tr_sum[mask] / height[mask]) / np.log10(chop_length))
    chop_zone = pd.Series(np.where(chop >= chop_level, 1, 0), index=df_work.index)

    # ------------------------------------------------------------------
    # Divergences via fractals
    # ------------------------------------------------------------------
    max_val = macd_2.rolling(window=div_lookback).max() * 1.5
    max_val = max_val.fillna(0)
    nsc = max_val
    nsv = max_val * -1
    midpoint = (nsc + nsv) / 2
    ploff = (nsc - midpoint) / 8

    # Confirm the center on the final bar of a complete, trailing window.
    center = macd_2.shift(radius)
    left = macd_2.shift(radius + 1).rolling(radius)
    right = macd_2.rolling(radius)
    fractal_top = center.where((center > left.max()) & (center > right.max()))
    fractal_bot = center.where((center < left.min()) & (center < right.min()))

    def divergences(extrema: pd.Series, prices: pd.Series, sign: int):
        # Compare successive confirmed extrema of the same kind at their source bars.
        price = prices.shift(radius).where(extrema.notna())
        price_change = sign * (price - price.ffill().shift())
        macd_change = sign * (extrema - extrema.ffill().shift())
        return (price_change > 0) & (macd_change < 0), (price_change < 0) & (macd_change > 0)

    reg_bearish_div, hid_bearish_div = divergences(fractal_top, high, 1)
    reg_bullish_div, hid_bullish_div = divergences(fractal_bot, low, -1)
    reg_bearish_div &= show_regular_bearish_div
    hid_bearish_div &= show_hidden_bearish_div
    reg_bullish_div &= show_regular_bullish_div
    hid_bullish_div &= show_hidden_bullish_div

    # ------------------------------------------------------------------
    # Signals
    # ------------------------------------------------------------------
    crossover_macd2_zero = (macd_2.shift(1) <= 0) & (macd_2 > 0)
    long_trend = (
        crossover_macd2_zero
        & (macd_1 < macd_2)
        & (macd_1.shift(1) < macd_1)
        & (macd_1 < 0)
        & show_trend_entry
    )

    crossover_macd2_macd1 = (macd_2.shift(1) <= macd_1.shift(1)) & (macd_2 > macd_1)
    long_counter = crossover_macd2_macd1 & (macd_2 < 0) & show_counter_trend

    crossunder_macd2_zero = (macd_2.shift(1) >= 0) & (macd_2 < 0)
    short_trend = (
        crossunder_macd2_zero
        & (macd_1 > macd_2)
        & (macd_1.shift(1) > macd_1)
        & (macd_1 > 0)
        & show_trend_entry
    )

    crossunder_macd2_macd1 = (macd_2.shift(1) >= macd_1.shift(1)) & (macd_2 < macd_1)
    short_counter = crossunder_macd2_macd1 & (macd_2 > 0) & show_counter_trend

    # ------------------------------------------------------------------
    # Assemble result DataFrame
    # ------------------------------------------------------------------
    result = pd.DataFrame(
        {
            "macd_1": macd_1,
            "macd_2": macd_2,
            "atlas_zone": atlas_zone,
            "chop": chop,
            "chop_zone": chop_zone,
            "fractal_top": fractal_top,
            "fractal_bot": fractal_bot,
            "regular_bearish_div": reg_bearish_div,
            "hidden_bearish_div": hid_bearish_div,
            "regular_bullish_div": reg_bullish_div,
            "hidden_bullish_div": hid_bullish_div,
            "long_trend_signal": long_trend,
            "long_counter_signal": long_counter,
            "short_trend_signal": short_trend,
            "short_counter_signal": short_counter,
            "buy_signal": long_trend | long_counter,
            "sell_signal": short_trend | short_counter,
            "ploff": ploff,
        }
    )

    if prefix:
        result = result.rename(columns={col: f"{prefix}_{col}" for col in result.columns})

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


double_macd_x.__doc__ = """
Name:
    Double MACD X

Description:
    A comprehensive trading indicator that combines two MACD indicators with different
        settings (12,26 and 5,15) along with Atlas zone detection, Choppiness index,
        divergence detection, and trading signals. The indicator provides trend and
        counter-trend entry signals based on the interaction between the two MACDs,
        while also identifying market conditions through Atlas and Choppiness zones.
        The indicator includes:
        - MACD 1: Traditional MACD with 12,26 periods
        - MACD 2: Fast MACD with 5,15 periods
        - Atlas Mini: Volatility-based market condition indicator
        - Choppiness Index: Market directionality indicator
        - Divergence Detection: Regular and hidden divergences on MACD 2
        - Trading Signals: Trend and counter-trend entry points

        https://www.tradingview.com/script/utTRFpv7-DOBLE-MACD-X/

    A strict fractal and its divergence appear on the confirmation bar,
    fractal_bars // 2 bars after the extremum. Buy and sell flags depend on
    MACD crossings, independently of the divergence flags. show_div_labels,
    show_atlas_zone and show_chop_zone are display options only and leave the
    numerical columns intact.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.double_macd_x. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    radius = fractal_bars // 2
    min_period = max(macd1_slow, macd2_slow, atlas_length, chop_length, div_lookback, fractal_bars, 2)
    ema_12 = df_work['close'].ewm(span=macd1_fast, adjust=False).mean()
    ema_26 = df_work['close'].ewm(span=macd1_slow, adjust=False).mean()
    macd_1 = ema_12 - ema_26
    ema_5 = df_work['close'].ewm(span=macd2_fast, adjust=False).mean()
    ema_15 = df_work['close'].ewm(span=macd2_slow, adjust=False).mean()
    macd_2 = ema_5 - ema_15

Availability:
    A five-bar fractal is confirmed two bars after its center. Default reference input, before
    filling or shifting: Leading missing rows by column: 0 (macd_1, macd_2, atlas_zone,
    chop_zone, regular_bearish_div, hidden_bearish_div, regular_bullish_div,
    hidden_bullish_div, long_trend_signal, long_counter_signal, short_trend_signal,
    short_counter_signal, buy_signal, sell_signal, ploff); 14 (chop); 10 (fractal_top); 24
    (fractal_bot).

Interpretation:
    Compare the fast and slow MACD lines. Read divergence flags at confirmation, two bars
    after the pivot.

Parameters:
    - high ('pd.Series'): High prices.
    - low ('pd.Series'): Low prices.
    - close ('pd.Series'): Closing prices.
    - macd1_fast ('int'): Used in df_work['close'].ewm(span=macd1_fast, adjust=False). Default is 12.
    - macd1_slow ('int'): Used in df_work['close'].ewm(span=macd1_slow, adjust=False). Default is 26.
    - macd2_fast ('int'): Used in df_work['close'].ewm(span=macd2_fast, adjust=False). Default is 5.
    - macd2_slow ('int'): Used in df_work['close'].ewm(span=macd2_slow, adjust=False). Default is 15.
    - atlas_length ('int'): ATLAS window in bars. Default is 20.
    - atlas_mult ('float'): Used in atlas_mult * df_work['close'].rolling(window=atlas_length).std(ddof=0). Default is 2.0.
    - atlas_ema_period ('int'): ATLAS EMA window in bars. Default is 120.
    - chop_length ('int'): CHOP window in bars. Default is 14.
    - chop_level ('float'): Used in chop >= chop_level. Default is 50.0.
    - div_lookback ('int'): Used in macd_2.rolling(window=div_lookback). Default is 100.
    - fractal_bars ('int'): Odd window width of at least three bars. Default is 5.
    - show_trend_entry ('bool'): Enable the show trend entry option when true. Default is True.
    - show_counter_trend ('bool'): Used in crossover_macd2_macd1 & (macd_2 < 0) & show_counter_trend. Default is False.
    - show_atlas_zone ('bool'): Enable the show atlas zone option when true. Default is True.
    - show_chop_zone ('bool'): Enable the show chop zone option when true. Default is True.
    - show_regular_bullish_div ('bool'): Enable the show regular bullish div option when true. Default is True.
    - show_regular_bearish_div ('bool'): Enable the show regular bearish div option when true. Default is True.
    - show_hidden_bullish_div ('bool'): Enable the show hidden bullish div option when true. Default is False.
    - show_hidden_bearish_div ('bool'): Enable the show hidden bearish div option when true. Default is False.
    - show_div_labels ('bool'): Enable the show div labels option when true. Default is True.
    - offset ('int'): Number of rows to shift the result. Default is 0.
    - fillna ('bool | float | str | None'): Optional missing-value fill directive. Default is None.
    - prefix ('str'): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``macd_1``, ``macd_2``, ``atlas_zone``, ``chop``, ``chop_zone``, ``fractal_top``, ``fractal_bot``, ``regular_bearish_div``, ``hidden_bearish_div``, ``regular_bullish_div``, ``hidden_bullish_div``, ``long_trend_signal``, ``long_counter_signal``, ``short_trend_signal``, ``short_counter_signal``, ``buy_signal``, ``sell_signal``, ``ploff``.

Column meaning + practical usage:
    macd_1:
        Fast moving average minus slow moving average.
    macd_2:
        Fast moving average minus slow moving average.
    atlas_zone:
        Compression flag derived from the relative Bollinger bandwidth.
    chop:
        Choppiness Index, measuring path length relative to the price range.
    chop_zone:
        Flag for the configured choppiness threshold.
    fractal_top:
        Confirmed MACD extremum. Read at confirmation, two bars after the center.
    fractal_bot:
        Confirmed MACD extremum. Read at confirmation, two bars after the center.
    regular_bearish_div:
        Regular bearish divergence against the previous confirmed extremum.
    hidden_bearish_div:
        Hidden bearish divergence against the previous confirmed extremum.
    regular_bullish_div:
        Regular bullish divergence against the previous confirmed extremum.
    hidden_bullish_div:
        Hidden bullish divergence against the previous confirmed extremum.
    long_trend_signal:
        Calculation in local variables: crossover_macd2_zero & (macd_1 < macd_2) &
        (macd_1.shift(1) < macd_1) & (macd_1 < 0) & show_trend_entry
    long_counter_signal:
        Calculation in local variables: crossover_macd2_macd1 & (macd_2 < 0) & show_counter_trend
    short_trend_signal:
        Calculation in local variables: crossunder_macd2_zero & (macd_1 > macd_2) &
        (macd_1.shift(1) > macd_1) & (macd_1 > 0) & show_trend_entry
    short_counter_signal:
        Calculation in local variables: crossunder_macd2_macd1 & (macd_2 > 0) & show_counter_trend
    buy_signal:
        Calculation in local variables: long_trend | long_counter
    sell_signal:
        Calculation in local variables: short_trend | short_counter
    ploff:
        Vertical plot spacing derived from the recent MACD maximum.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['macd_1', 'macd_2', 'atlas_zone', 'chop', 'chop_zone', 'fractal_top', 'fractal_bot', 'regular_bearish_div', 'hidden_bearish_div', 'regular_bullish_div', 'hidden_bullish_div', 'long_trend_signal', 'long_counter_signal', 'short_trend_signal', 'short_counter_signal', 'buy_signal', 'sell_signal', 'ploff']
    df[columns] = bta.double_macd_x(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.double_macd_x(df['high'], df['low'], df['close'])
    df['custom_macd_1'] = result['macd_1']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.double_macd_x(df['high'], df['low'], df['close']).add_prefix('double_macd_x_')
    df = df.join(result)

    # Practical usage: select rows where regular_bearish_div is active
    signals = df.loc[df['regular_bearish_div'].fillna(False)]

    # Method 4: Call through the pandas accessor
    result = df.bta.double_macd_x()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("double_macd_x", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.tradingview.com/script/utTRFpv7-DOBLE-MACD-X/
"""


def test():
    """
    Test function for the double_macd_x indicator.

    Uses the generic test harness in bamboo_ta.bamboo_ta to ensure the indicator
    can be instantiated and executed without raising errors.
    """
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["double_macd_x"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:  # pragma: no cover - diagnostic helper
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
