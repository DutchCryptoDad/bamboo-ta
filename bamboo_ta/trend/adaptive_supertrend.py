# -*- coding: utf-8 -*-
# adaptive_supertrend.py
"""Adaptive SuperTrend indicator with squeeze and multi-filter signals."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    calculate_atr,
    calculate_rma,
    calculate_sma,
    calculate_stdev,
    crossover,
    crossunder,
    finalize_dataframe,
    get_offset,
    verify_series,
)


def adaptive_supertrend(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    atr_length: int = 14,
    multiplier: float = 2.8,
    rsi_length: int = 14,
    adx_length: int = 14,
    bb_length: int = 20,
    bb_mult: float = 2.0,
    kc_mult: float = 1.5,
    adx_threshold: float = 25.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Adaptive SuperTrend."""

    # ------------------------------------------------------------------ #
    # Parameter normalisation
    # ------------------------------------------------------------------ #
    atr_length = max(int(atr_length), 1)
    multiplier = float(multiplier)
    rsi_length = max(int(rsi_length), 1)
    adx_length = max(int(adx_length), 1)
    bb_length = max(int(bb_length), 1)
    bb_mult = float(bb_mult)
    kc_mult = float(kc_mult)
    adx_threshold = float(adx_threshold)
    offset = get_offset(offset)

    min_period = max(atr_length, rsi_length, adx_length, bb_length) + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)

    if high is None or low is None or close is None:
        return None

    # ------------------------------------------------------------------ #
    # 1. ATR (Wilder/RMA — matches Pine ta.atr)
    # ------------------------------------------------------------------ #
    prev_close = close.shift(1)
    tr = pd.concat(
        [
            (high - low),
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr = calculate_rma(tr, atr_length)

    # ------------------------------------------------------------------ #
    # 2. SuperTrend (direction + line) — stateful recurrence
    # ------------------------------------------------------------------ #
    hl2 = (high + low) / 2.0
    matr = multiplier * atr
    raw_upper = hl2 + matr
    raw_lower = hl2 - matr

    upper_arr = raw_upper.to_numpy(dtype=float, copy=True)
    lower_arr = raw_lower.to_numpy(dtype=float, copy=True)
    close_arr = close.to_numpy(dtype=float, copy=False)
    n = len(close_arr)

    direction_arr = np.full(n, np.nan, dtype=float)
    trend_arr = np.full(n, np.nan, dtype=float)

    cur_dir = 1.0  # start bullish
    for i in range(1, n):
        # Ratchet bands
        if cur_dir > 0 and lower_arr[i] < lower_arr[i - 1]:
            lower_arr[i] = lower_arr[i - 1]
        if cur_dir < 0 and upper_arr[i] > upper_arr[i - 1]:
            upper_arr[i] = upper_arr[i - 1]

        # Direction flip
        if close_arr[i] > upper_arr[i - 1]:
            cur_dir = 1.0
        elif close_arr[i] < lower_arr[i - 1]:
            cur_dir = -1.0

        direction_arr[i] = cur_dir
        trend_arr[i] = lower_arr[i] if cur_dir > 0 else upper_arr[i]

    # Blank warm-up bars
    direction_arr[:atr_length] = np.nan

    st_direction = pd.Series(direction_arr, index=close.index)
    st_trend = pd.Series(trend_arr, index=close.index)

    # Direction change on current bar
    dir_change = st_direction.diff()

    # ------------------------------------------------------------------ #
    # 3. RSI (Wilder / RMA-based — matches Pine ta.rsi)
    # ------------------------------------------------------------------ #
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)
    avg_gain = calculate_rma(gain, rsi_length)
    avg_loss = calculate_rma(loss, rsi_length)
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))

    rsi_cross_up = crossover(rsi, pd.Series(50.0, index=close.index))
    rsi_cross_dn = crossunder(rsi, pd.Series(50.0, index=close.index))

    # ------------------------------------------------------------------ #
    # 4. ADX / DMI (Wilder-style — matches Pine ta.dmi)
    # ------------------------------------------------------------------ #
    up_move = high.diff()
    dn_move = -(low.diff())

    plus_dm = np.where((up_move > dn_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((dn_move > up_move) & (dn_move > 0), dn_move, 0.0)

    plus_dm_s = calculate_rma(pd.Series(plus_dm, index=close.index), adx_length)
    minus_dm_s = calculate_rma(pd.Series(minus_dm, index=close.index), adx_length)

    atr_adx = calculate_rma(tr, adx_length)
    plus_di = 100.0 * plus_dm_s / atr_adx.replace(0.0, np.nan)
    minus_di = 100.0 * minus_dm_s / atr_adx.replace(0.0, np.nan)

    sum_di = (plus_di + minus_di).replace(0.0, np.nan)
    dx = 100.0 * (plus_di - minus_di).abs() / sum_di
    adx = calculate_rma(dx, adx_length)

    # ------------------------------------------------------------------ #
    # 5. Squeeze / Consolidation Filter
    #    Consolidating when BB is entirely inside KC (either band)
    # ------------------------------------------------------------------ #
    bb_basis = calculate_sma(close, bb_length)
    bb_dev = bb_mult * calculate_stdev(close, bb_length, ddof=0)
    bb_upper = bb_basis + bb_dev
    bb_lower = bb_basis - bb_dev

    kc_basis = calculate_sma(close, bb_length)
    kc_range = calculate_sma(tr, bb_length)  # Pine: ta.sma(ta.tr, 20)
    kc_upper = kc_basis + kc_mult * kc_range
    kc_lower = kc_basis - kc_mult * kc_range

    # Pine: upper_bb < upper_kc OR lower_bb > lower_kc
    is_consolidating = (bb_upper < kc_upper) | (bb_lower > kc_lower)

    # ------------------------------------------------------------------ #
    # 6. Entry signals (gate on consolidation + ADX)
    # ------------------------------------------------------------------ #
    # A signal fires when:
    #   - SuperTrend direction flips  OR  direction matches RSI-50 crossover
    #   - AND market is NOT consolidating, or ADX confirms strong trend
    trend_gate = (~is_consolidating) | (adx > adx_threshold)

    long_signal = ((dir_change < 0) | ((st_direction < 0) & rsi_cross_up)) & trend_gate
    short_signal = ((dir_change > 0) | ((st_direction > 0) & rsi_cross_dn)) & trend_gate

    # ------------------------------------------------------------------ #
    # 7. Assemble output DataFrame
    # ------------------------------------------------------------------ #
    props = f"_{atr_length}_{multiplier}"
    pfx = f"{prefix}_" if prefix else ""

    # Human-readable market state label — mirrors Pine dashboard "Market State" cell
    market_state = is_consolidating.map({True: "RANGING", False: "TRENDING"})

    market_state_col = f"{pfx}ast_market_state{props}"

    result = pd.DataFrame(index=close.index)
    result.loc[:, f"{pfx}ast_trend{props}"] = st_trend
    result.loc[:, f"{pfx}ast_direction{props}"] = st_direction
    result.loc[:, f"{pfx}ast_upper_band{props}"] = pd.Series(upper_arr, index=close.index)
    result.loc[:, f"{pfx}ast_lower_band{props}"] = pd.Series(lower_arr, index=close.index)
    result.loc[:, f"{pfx}ast_rsi{props}"] = rsi
    result.loc[:, f"{pfx}ast_adx{props}"] = adx
    result.loc[:, f"{pfx}ast_plus_di{props}"] = plus_di
    result.loc[:, f"{pfx}ast_minus_di{props}"] = minus_di
    result.loc[:, f"{pfx}ast_squeeze{props}"] = is_consolidating.astype(int)
    result.loc[:, market_state_col] = market_state
    result.loc[:, f"{pfx}ast_trend_strength{props}"] = adx.round(0).astype(
        "Int64"
    )  # integer ADX, matches Pine ## display
    result.loc[:, f"{pfx}ast_long_signal{props}"] = long_signal.astype(int)
    result.loc[:, f"{pfx}ast_short_signal{props}"] = short_signal.astype(int)

    result = finalize_dataframe(
        result,
        offset=offset,
        fillna=fillna,
        string_columns=[market_state_col],
    )
    return result


adaptive_supertrend.__doc__ = """
Name:
    Adaptive SuperTrend

Description:
    The Adaptive SuperTrend combines a standard ATR-based SuperTrend line with three
        independent confirmation filters — RSI momentum, ADX trend strength, and a
        Bollinger-Band / Keltner-Channel squeeze detector — to produce high-quality
        directional signals that are suppressed during ranging, low-momentum markets.

        Key Features:
        - SuperTrend line and direction computed with Wilder-style (RMA) ATR, matching
        Pine Script's ta.supertrend() semantics exactly.
        - RSI (Wilder/RMA) crossover through the 50 level used as secondary confirmation:
        an RSI-50 cross in the current trend direction generates an additional signal even
        when no SuperTrend flip has occurred.
        - ADX / DMI computed with Wilder smoothing (matching Pine ta.dmi) provides a
        quantitative trend-strength gate: signals are allowed through only when the market
        is trending (not consolidating) or when ADX exceeds the configured threshold.
        - Squeeze filter identifies consolidation by comparing Bollinger Bands to Keltner
        Channels: when BB is contained within KC, the market is in a squeeze/ranging phase
        and signals are gated out unless ADX confirms otherwise.
        - All outputs are independent Series — no strategy state (TP/SL/position tracking)
        is included, keeping the module pure and composable.
        How to read outputs:
        - ast_market_state      : "TRENDING" or "RANGING" — direct label for the current market regime
        - ast_squeeze == 1      : Same as RANGING (numeric flag for arithmetic/filtering use)
        - ast_adx           : Raw ADX float 0-100 (trend strength; >25 = trending, >50 = strong trend)
        - ast_trend_strength    : ADX rounded to integer — matches the Pine dashboard "Trend Strength" cell exactly
        - ast_long_signal == 1  : Bullish entry signal (SuperTrend flipped up or RSI crossed 50 upwards while bullish)
        - ast_short_signal == 1 : Bearish entry signal (SuperTrend flipped down or RSI crossed 50 downwards while bearish)
        - ast_direction > 0     : Bullish SuperTrend regime
        - ast_direction < 0     : Bearish SuperTrend regime

        Original Pine Script: "Adaptive AI SuperTrend [AlgoPoint]" by Harmony Algo & AlgoPoint.
        https://www.tradingview.com/
        The squeeze detection logic is inspired by John Carter's TTM Squeeze, using the
        relationship between Bollinger Bands and Keltner Channels as a proxy for
        compression before an expansion move.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.adaptive_supertrend. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    atr_length = max(int(atr_length), 1)
    multiplier = float(multiplier)
    rsi_length = max(int(rsi_length), 1)
    adx_length = max(int(adx_length), 1)
    bb_length = max(int(bb_length), 1)
    bb_mult = float(bb_mult)
    kc_mult = float(kc_mult)
    adx_threshold = float(adx_threshold)

Availability:
    Leading missing rows on the default reference input: 13
    (ast_trend_14_2.8, ast_upper_band_14_2.8, ast_lower_band_14_2.8, ast_plus_di_14_2.8,
    ast_minus_di_14_2.8); 14 (ast_direction_14_2.8, ast_rsi_14_2.8); 26 (ast_adx_14_2.8); 0
    (ast_squeeze_14_2.8, ast_market_state_14_2.8, ast_trend_strength_14_2.8,
    ast_long_signal_14_2.8, ast_short_signal_14_2.8).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - atr_length (int): Window for average true range in bars. Default is 14.
    - multiplier (float): Scale factor for the calculated distance. Default is 2.8.
    - rsi_length (int): RSI window in bars. Default is 14.
    - adx_length (int): ADX window in bars. Default is 14.
    - bb_length (int): Bollinger window in bars. Default is 20.
    - bb_mult (float): Used in bb_mult * calculate_stdev(close, bb_length, ddof=0). Default is 2.0.
    - kc_mult (float): Used in kc_mult * kc_range. Default is 1.5.
    - adx_threshold (float): Used in adx > adx_threshold. Default is 25.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ast_trend_14_2.8``, ``ast_direction_14_2.8``, ``ast_upper_band_14_2.8``, ``ast_lower_band_14_2.8``, ``ast_rsi_14_2.8``, ``ast_adx_14_2.8``, ``ast_plus_di_14_2.8``, ``ast_minus_di_14_2.8``, ``ast_squeeze_14_2.8``, ``ast_market_state_14_2.8``, ``ast_trend_strength_14_2.8``, ``ast_long_signal_14_2.8``, ``ast_short_signal_14_2.8``.

Column meaning + practical usage:
    ast_trend_14_2.8:
        ast trend (Adaptive SuperTrend). Access this field with result['ast_trend_14_2.8'].
    ast_direction_14_2.8:
        Direction state. Compare with the previous row to isolate transitions.
    ast_upper_band_14_2.8:
        ast upper band (Adaptive SuperTrend). Access this field with
        result['ast_upper_band_14_2.8'].
    ast_lower_band_14_2.8:
        ast lower band (Adaptive SuperTrend). Access this field with
        result['ast_lower_band_14_2.8'].
    ast_rsi_14_2.8:
        ast rsi (Adaptive SuperTrend). Access this field with result['ast_rsi_14_2.8'].
    ast_adx_14_2.8:
        Trend strength independent of direction. Compare DMP and DMN for direction.
    ast_plus_di_14_2.8:
        ast plus di (Adaptive SuperTrend). Access this field with result['ast_plus_di_14_2.8'].
    ast_minus_di_14_2.8:
        ast minus di (Adaptive SuperTrend). Access this field with
        result['ast_minus_di_14_2.8'].
    ast_squeeze_14_2.8:
        ast squeeze (Adaptive SuperTrend). Access this field with result['ast_squeeze_14_2.8'].
    ast_market_state_14_2.8:
        ast market state (Adaptive SuperTrend). Access this field with
        result['ast_market_state_14_2.8'].
    ast_trend_strength_14_2.8:
        ast trend strength (Adaptive SuperTrend). Access this field with
        result['ast_trend_strength_14_2.8'].
    ast_long_signal_14_2.8:
        ast long signal (Adaptive SuperTrend). Access this field with
        result['ast_long_signal_14_2.8'].
    ast_short_signal_14_2.8:
        ast short signal (Adaptive SuperTrend). Access this field with
        result['ast_short_signal_14_2.8'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ast_trend_14_2.8', 'ast_direction_14_2.8', 'ast_upper_band_14_2.8', 'ast_lower_band_14_2.8', 'ast_rsi_14_2.8', 'ast_adx_14_2.8', 'ast_plus_di_14_2.8', 'ast_minus_di_14_2.8', 'ast_squeeze_14_2.8', 'ast_market_state_14_2.8', 'ast_trend_strength_14_2.8', 'ast_long_signal_14_2.8', 'ast_short_signal_14_2.8']
    df[columns] = bta.adaptive_supertrend(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.adaptive_supertrend(df['high'], df['low'], df['close'])
    df['custom_ast_trend_14_2.8'] = result['ast_trend_14_2.8']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.adaptive_supertrend(df['high'], df['low'], df['close']).add_prefix('adaptive_supertrend_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'ast_upper_band_14_2.8', 'ast_lower_band_14_2.8']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.adaptive_supertrend()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("adaptive_supertrend", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.tradingview.com/
"""


def test():
    """Test function for the adaptive_supertrend indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["adaptive_supertrend"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
