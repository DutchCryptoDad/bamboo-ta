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
    min_period = max(
        macd1_slow,
        macd2_slow,
        atlas_length,
        chop_length,
        div_lookback,
        fractal_bars + 2,
        2,
    )
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    df_work = pd.DataFrame({'high': high, 'low': low, 'close': close}).copy()

    # ------------------------------------------------------------------
    # MACD calculations
    # ------------------------------------------------------------------
    ema_12 = df_work['close'].ewm(span=macd1_fast, adjust=False).mean()
    ema_26 = df_work['close'].ewm(span=macd1_slow, adjust=False).mean()
    macd_1 = ema_12 - ema_26

    ema_5 = df_work['close'].ewm(span=macd2_fast, adjust=False).mean()
    ema_15 = df_work['close'].ewm(span=macd2_slow, adjust=False).mean()
    macd_2 = ema_5 - ema_15

    # ------------------------------------------------------------------
    # Atlas Mini
    # ------------------------------------------------------------------
    basis = df_work['close'].rolling(window=atlas_length).mean()
    dev = atlas_mult * df_work['close'].rolling(window=atlas_length).std(ddof=0)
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
    high_low = df_work['high'] - df_work['low']
    high_close = (df_work['high'] - df_work['close'].shift()).abs()
    low_close = (df_work['low'] - df_work['close'].shift()).abs()
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    tr_sum = tr.rolling(window=chop_length).sum()

    prev_close = df_work['close'].shift(1)
    lower_bound = pd.Series(
        np.where(df_work['low'] <= prev_close, df_work['low'], prev_close),
        index=df_work.index,
    )
    upper_bound = pd.Series(
        np.where(df_work['high'] >= prev_close, df_work['high'], prev_close),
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

    def find_fractals(series: pd.Series, window: int = 5):
        tops = pd.Series(index=series.index, dtype=float)
        bottoms = pd.Series(index=series.index, dtype=float)

        series_values = series.to_numpy()
        tops_values = tops.to_numpy(copy=True)
        bottoms_values = bottoms.to_numpy(copy=True)
        for i in range(2, len(series) - 2):
            if i < 4 or i >= len(series) - 2:
                continue

            if (
                series_values[i - 2] > series_values[i - 4]
                and series_values[i - 2] > series_values[i - 3]
                and series_values[i - 2] > series_values[i - 1]
                and series_values[i - 2] > series_values[i]
            ):
                tops_values[i] = series_values[i - 2]

            if (
                series_values[i - 2] < series_values[i - 4]
                and series_values[i - 2] < series_values[i - 3]
                and series_values[i - 2] < series_values[i - 1]
                and series_values[i - 2] < series_values[i]
            ):
                bottoms_values[i] = series_values[i - 2]
        tops.iloc[:] = tops_values
        bottoms.iloc[:] = bottoms_values

        return tops, bottoms

    fractal_top, fractal_bot = find_fractals(macd_2, window=fractal_bars)

    def get_divergences(macd_series, high_prices, low_prices, fractal_tops, fractal_bottoms):
        regular_bearish = pd.Series(False, index=macd_series.index)
        hidden_bearish = pd.Series(False, index=macd_series.index)
        regular_bullish = pd.Series(False, index=macd_series.index)
        hidden_bullish = pd.Series(False, index=macd_series.index)

        last_top_macd = last_top_price = last_top_idx = None
        last_bot_macd = last_bot_price = last_bot_idx = None

        fractal_tops_values = fractal_tops.to_numpy()
        high_prices_values = high_prices.to_numpy()
        macd_series_values = macd_series.to_numpy()
        regular_bearish_values = regular_bearish.to_numpy(copy=True)
        hidden_bearish_values = hidden_bearish.to_numpy(copy=True)
        fractal_bottoms_values = fractal_bottoms.to_numpy()
        low_prices_values = low_prices.to_numpy()
        regular_bullish_values = regular_bullish.to_numpy(copy=True)
        hidden_bullish_values = hidden_bullish.to_numpy(copy=True)
        for i in range(len(macd_series)):
            if pd.notna(fractal_tops_values[i]):
                if last_top_macd is not None and i - last_top_idx > 2:
                    if high_prices_values[i - 2] > last_top_price and macd_series_values[i - 2] < last_top_macd:
                        regular_bearish_values[i] = True
                    if high_prices_values[i - 2] < last_top_price and macd_series_values[i - 2] > last_top_macd:
                        hidden_bearish_values[i] = True
                last_top_macd = macd_series_values[i - 2]
                last_top_price = high_prices_values[i - 2]
                last_top_idx = i

            if pd.notna(fractal_bottoms_values[i]):
                if last_bot_macd is not None and i - last_bot_idx > 2:
                    if low_prices_values[i - 2] < last_bot_price and macd_series_values[i - 2] > last_bot_macd:
                        regular_bullish_values[i] = True
                    if low_prices_values[i - 2] > last_bot_price and macd_series_values[i - 2] < last_bot_macd:
                        hidden_bullish_values[i] = True
                last_bot_macd = macd_series_values[i - 2]
                last_bot_price = low_prices_values[i - 2]
                last_bot_idx = i
        regular_bearish.iloc[:] = regular_bearish_values
        hidden_bearish.iloc[:] = hidden_bearish_values
        regular_bullish.iloc[:] = regular_bullish_values
        hidden_bullish.iloc[:] = hidden_bullish_values

        return regular_bearish, hidden_bearish, regular_bullish, hidden_bullish

    reg_bearish_div, hid_bearish_div, reg_bullish_div, hid_bullish_div = get_divergences(
        macd_2, df_work['high'], df_work['low'], fractal_top, fractal_bot
    )
    reg_bearish_div &= show_regular_bearish_div
    hid_bearish_div &= show_hidden_bearish_div
    reg_bullish_div &= show_regular_bullish_div
    hid_bullish_div &= show_hidden_bullish_div

    # ------------------------------------------------------------------
    # Signals
    # ------------------------------------------------------------------
    crossover_macd2_zero = (macd_2.shift(1) <= 0) & (macd_2 > 0)
    long_trend = (
        crossover_macd2_zero &
        (macd_1 < macd_2) &
        (macd_1.shift(1) < macd_1) &
        (macd_1 < 0) &
        show_trend_entry
    )

    crossover_macd2_macd1 = (macd_2.shift(1) <= macd_1.shift(1)) & (macd_2 > macd_1)
    long_counter = crossover_macd2_macd1 & (macd_2 < 0) & show_counter_trend

    crossunder_macd2_zero = (macd_2.shift(1) >= 0) & (macd_2 < 0)
    short_trend = (
        crossunder_macd2_zero &
        (macd_1 > macd_2) &
        (macd_1.shift(1) > macd_1) &
        (macd_1 > 0) &
        show_trend_entry
    )

    crossunder_macd2_macd1 = (macd_2.shift(1) >= macd_1.shift(1)) & (macd_2 < macd_1)
    short_counter = crossunder_macd2_macd1 & (macd_2 > 0) & show_counter_trend

    # ------------------------------------------------------------------
    # Assemble result DataFrame
    # ------------------------------------------------------------------
    result = pd.DataFrame({
        'macd_1': macd_1,
        'macd_2': macd_2,
        'atlas_zone': atlas_zone,
        'chop': chop,
        'chop_zone': chop_zone,
        'fractal_top': fractal_top if show_div_labels else fractal_top,  # retained for plotting
        'fractal_bot': fractal_bot if show_div_labels else fractal_bot,
        'regular_bearish_div': reg_bearish_div,
        'hidden_bearish_div': hid_bearish_div,
        'regular_bullish_div': reg_bullish_div,
        'hidden_bullish_div': hid_bullish_div,
        'long_trend_signal': long_trend,
        'long_counter_signal': long_counter,
        'short_trend_signal': short_trend,
        'short_counter_signal': short_counter,
        'buy_signal': long_trend | long_counter,
        'sell_signal': short_trend | short_counter,
        'ploff': ploff,
    })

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

Parameters:
    - high ('pd.Series'): High prices.
    - low ('pd.Series'): Low prices.
    - close ('pd.Series'): Closing prices.
    - macd1_fast ('int'): Controls the macd1 fast calculation. Default is 12.
    - macd1_slow ('int'): Controls the macd1 slow calculation. Default is 26.
    - macd2_fast ('int'): Controls the macd2 fast calculation. Default is 5.
    - macd2_slow ('int'): Controls the macd2 slow calculation. Default is 15.
    - atlas_length ('int'): Controls the atlas length calculation. Default is 20.
    - atlas_mult ('float'): Controls the atlas mult calculation. Default is 2.0.
    - atlas_ema_period ('int'): Controls the atlas ema period calculation. Default is 120.
    - chop_length ('int'): Controls the chop length calculation. Default is 14.
    - chop_level ('float'): Controls the chop level calculation. Default is 50.0.
    - div_lookback ('int'): Controls the div lookback calculation. Default is 100.
    - fractal_bars ('int'): Controls the fractal bars calculation. Default is 5.
    - show_trend_entry ('bool'): Controls the show trend entry calculation. Default is True.
    - show_counter_trend ('bool'): Controls the show counter trend calculation. Default is False.
    - show_atlas_zone ('bool'): Controls the show atlas zone calculation. Default is True.
    - show_chop_zone ('bool'): Controls the show chop zone calculation. Default is True.
    - show_regular_bullish_div ('bool'): Controls the show regular bullish div calculation. Default is True.
    - show_regular_bearish_div ('bool'): Controls the show regular bearish div calculation. Default is True.
    - show_hidden_bullish_div ('bool'): Controls the show hidden bullish div calculation. Default is False.
    - show_hidden_bearish_div ('bool'): Controls the show hidden bearish div calculation. Default is False.
    - show_div_labels ('bool'): Controls the show div labels calculation. Default is True.
    - offset ('int'): Number of rows to shift the result. Default is 0.
    - fillna ('bool | float | str | None'): Optional missing-value fill directive. Default is None.
    - prefix ('str'): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``macd_1``, ``macd_2``, ``atlas_zone``, ``chop``, ``chop_zone``, ``fractal_top``, ``fractal_bot``, ``regular_bearish_div``, ``hidden_bearish_div``, ``regular_bullish_div``, ``hidden_bullish_div``, ``long_trend_signal``, ``long_counter_signal``, ``short_trend_signal``, ``short_counter_signal``, ``buy_signal``, ``sell_signal``, ``ploff``.

Column meaning + practical usage:
    macd_1:
        Output component; interpret its level or state using the Description and Formula above.
    macd_2:
        Output component; interpret its level or state using the Description and Formula above.
    atlas_zone:
        Output component; interpret its level or state using the Description and Formula above.
    chop:
        Output component; interpret its level or state using the Description and Formula above.
    chop_zone:
        Output component; interpret its level or state using the Description and Formula above.
    fractal_top:
        Output component; interpret its level or state using the Description and Formula above.
    fractal_bot:
        Output component; interpret its level or state using the Description and Formula above.
    regular_bearish_div:
        Output component; interpret its level or state using the Description and Formula above.
    hidden_bearish_div:
        Output component; interpret its level or state using the Description and Formula above.
    regular_bullish_div:
        Output component; interpret its level or state using the Description and Formula above.
    hidden_bullish_div:
        Output component; interpret its level or state using the Description and Formula above.
    long_trend_signal:
        Output component; interpret its level or state using the Description and Formula above.
    long_counter_signal:
        Output component; interpret its level or state using the Description and Formula above.
    short_trend_signal:
        Output component; interpret its level or state using the Description and Formula above.
    short_counter_signal:
        Output component; interpret its level or state using the Description and Formula above.
    buy_signal:
        Output component; interpret its level or state using the Description and Formula above.
    sell_signal:
        Output component; interpret its level or state using the Description and Formula above.
    ploff:
        Output component; interpret its level or state using the Description and Formula above.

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

        test_indicator(globals()['double_macd_x'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:  # pragma: no cover - diagnostic helper
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
