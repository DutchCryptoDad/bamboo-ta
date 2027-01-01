"""Bamboo TA calculations for root derivation loop."""

# -*- coding: utf-8 -*-
# root_derivation_loop.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    calculate_ema,
    calculate_rma,
    calculate_sma,
    calculate_smma,
    finalize_dataframe,
    get_offset,
    verify_series,
)


def _fmt(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def _wma(series: pd.Series, length: int) -> pd.Series:
    weights = np.arange(1, length + 1, dtype=float)
    return series.rolling(window=length).apply(
        lambda x: np.dot(x, weights) / weights.sum(), raw=True
    )


def _vwma(series: pd.Series, volume: pd.Series, length: int) -> pd.Series:
    return (series * volume).rolling(window=length).sum() / volume.rolling(window=length).sum()


def _dema(series: pd.Series, length: int) -> pd.Series:
    e1 = calculate_ema(series, length)
    e2 = calculate_ema(e1, length)
    return (2.0 * e1) - e2


def _tema(series: pd.Series, length: int) -> pd.Series:
    e1 = calculate_ema(series, length)
    e2 = calculate_ema(e1, length)
    e3 = calculate_ema(e2, length)
    return (3.0 * e1) - (3.0 * e2) + e3


def _hma(series: pd.Series, length: int) -> pd.Series:
    half = max(length // 2, 1)
    root = max(int(np.sqrt(length)), 1)
    w1 = _wma(series, half)
    w2 = _wma(series, length)
    return _wma((2.0 * w1) - w2, root)


def _lsma(series: pd.Series, length: int) -> pd.Series:
    x = np.arange(length, dtype=float)

    def _linreg_last(y: np.ndarray) -> float:
        if np.isnan(y).any():
            return np.nan
        slope, intercept = np.polyfit(x, y, 1)
        return slope * (length - 1) + intercept

    return series.rolling(window=length).apply(_linreg_last, raw=True)


def _alma(series: pd.Series, length: int, offset: float = 0.0, sigma: float = 20.0) -> pd.Series:
    m = offset * (length - 1)
    s = length / sigma if sigma != 0 else 1.0
    weights = np.exp(-((np.arange(length) - m) ** 2) / (2 * s * s))
    weights = weights / weights.sum()
    return series.rolling(window=length).apply(lambda x: np.dot(x, weights), raw=True)


def _zlsma(series: pd.Series, length: int) -> pd.Series:
    l1 = _lsma(series, length)
    l2 = _lsma(l1, length)
    return (2.0 * l1) - l2


def _kama(series: pd.Series, length: int, fast: int = 2, slow: int = 30) -> pd.Series:
    change = (series - series.shift(length)).abs()
    volatility = series.diff().abs().rolling(window=length).sum()
    er = change / volatility.replace(0.0, np.nan)
    fast_sc = 2.0 / (fast + 1.0)
    slow_sc = 2.0 / (slow + 1.0)
    sc = ((er * (fast_sc - slow_sc)) + slow_sc) ** 2

    out = np.full(len(series), np.nan, dtype=float)
    for i in range(len(series)):
        price_i = series.iat[i]
        if i == 0 or np.isnan(price_i):
            out[i] = price_i
        else:
            prev = out[i - 1]
            if np.isnan(prev):
                prev = series.iat[i - 1]
            alpha = sc.iat[i] if pd.notna(sc.iat[i]) else 0.0
            out[i] = prev + alpha * (price_i - prev)
    return pd.Series(out, index=series.index, dtype=float)


def _jma(series: pd.Series, length: int, phase: float = 0.0) -> pd.Series:
    # Adapted from local jurik_moving_average implementation.
    n = len(series)
    out = np.zeros(n, dtype=float)
    if n == 0:
        return pd.Series(dtype=float)

    volty = np.zeros(n, dtype=float)
    v_sum = np.zeros(n, dtype=float)
    price0 = float(series.iloc[0])
    out[0] = ma1 = u_band = l_band = price0
    det0 = det1 = 0.0

    sum_length = 10
    length_adj = 0.5 * (length - 1)
    pr = 0.5 if phase < -100 else (2.5 if phase > 100 else 1.5 + phase * 0.01)
    length1 = max((np.log(np.sqrt(max(length_adj, 1e-9))) / np.log(2.0)) + 2.0, 0)
    pow1 = max(length1 - 2.0, 0.5)
    length2 = length1 * np.sqrt(max(length_adj, 1e-9))
    bet = length2 / (length2 + 1.0)
    beta = 0.45 * (length - 1) / (0.45 * (length - 1) + 2.0)

    for i in range(1, n):
        price = float(series.iat[i])
        del1 = price - u_band
        del2 = price - l_band
        volty[i] = max(abs(del1), abs(del2)) if abs(del1) != abs(del2) else 0.0
        v_sum[i] = v_sum[i - 1] + (volty[i] - volty[max(i - sum_length, 0)]) / sum_length
        avg_volty = np.mean(v_sum[max(i - 65, 0) : i + 1])
        d_volty = 0.0 if avg_volty == 0.0 else volty[i] / avg_volty
        r_volty = max(1.0, min(np.power(length1, 1.0 / pow1), d_volty))

        kv = np.power(bet, np.sqrt(np.power(r_volty, pow1)))
        u_band = price if del1 > 0 else price - (kv * del1)
        l_band = price if del2 < 0 else price - (kv * del2)

        alpha = np.power(beta, np.power(r_volty, pow1))
        ma1 = ((1.0 - alpha) * price) + (alpha * ma1)
        det0 = ((price - ma1) * (1.0 - beta)) + (beta * det0)
        ma2 = ma1 + pr * det0
        det1 = ((ma2 - out[i - 1]) * (1.0 - alpha) * (1.0 - alpha)) + (alpha * alpha * det1)
        out[i] = out[i - 1] + det1

    out[: length - 1] = np.nan
    return pd.Series(out, index=series.index, dtype=float)


def _t3(series: pd.Series, length: int, b: float = 0.5) -> pd.Series:
    e1 = calculate_ema(series, length)
    e2 = calculate_ema(e1, length)
    e3 = calculate_ema(e2, length)
    e4 = calculate_ema(e3, length)
    e5 = calculate_ema(e4, length)
    e6 = calculate_ema(e5, length)
    c1 = -(b**3)
    c2 = (3 * b * b) + (3 * b**3)
    c3 = -(6 * b * b) - (3 * b) - (3 * b**3)
    c4 = 1 + (3 * b) + (3 * b * b) + (b**3)
    return (c1 * e6) + (c2 * e5) + (c3 * e4) + (c4 * e3)


def _frama(series: pd.Series, length: int) -> pd.Series:
    length = max(int(length), 2)
    if length % 2 != 0:
        length += 1
    half = length // 2
    out = np.full(len(series), np.nan, dtype=float)
    if len(series) == 0:
        return pd.Series(dtype=float)
    out[0] = float(series.iat[0])
    for i in range(1, len(series)):
        if i < length:
            out[i] = float(series.iat[i])
            continue
        s = series.iloc[i - length + 1 : i + 1]
        s1 = s.iloc[:half]
        s2 = s.iloc[half:]
        n1 = (s1.max() - s1.min()) / half
        n2 = (s2.max() - s2.min()) / half
        n3 = (s.max() - s.min()) / length
        if n1 > 0 and n2 > 0 and n3 > 0:
            dim = (np.log(n1 + n2) - np.log(n3)) / np.log(2.0)
        else:
            dim = 1.0
        alpha = np.exp(-4.6 * (dim - 1.0))
        alpha = min(max(alpha, 0.01), 1.0)
        out[i] = alpha * float(series.iat[i]) + (1.0 - alpha) * out[i - 1]
    return pd.Series(out, index=series.index, dtype=float)


def _ma_switch(src: pd.Series, volume: pd.Series, length: int, ma_type: str) -> pd.Series:
    ma_type = ma_type.upper()
    if ma_type == "SMA":
        return calculate_sma(src, length)
    if ma_type == "EMA":
        return calculate_ema(src, length)
    if ma_type == "WMA":
        return _wma(src, length)
    if ma_type == "VWMA":
        return _vwma(src, volume, length)
    if ma_type == "DEMA":
        return _dema(src, length)
    if ma_type == "TEMA":
        return _tema(src, length)
    if ma_type == "RMA":
        return calculate_rma(src, length)
    if ma_type == "HMA":
        return _hma(src, length)
    if ma_type == "LSMA":
        return _lsma(src, length)
    if ma_type == "SMMA":
        return calculate_smma(src, length)
    if ma_type == "ALMA":
        return _alma(src, length, 0.0, 20.0)
    if ma_type == "ZLSMA":
        return _zlsma(src, length)
    if ma_type == "FRAMA":
        return _frama(src, length)
    if ma_type == "KAMA":
        return _kama(src, length)
    if ma_type == "JMA":
        return _jma(src, length, phase=0.5)
    if ma_type == "T3":
        return _t3(src, length, b=0.5)
    raise ValueError(f"Unsupported ma_type: {ma_type}")


def _rmsd(src: pd.Series, benchmark: pd.Series, length: int) -> pd.Series:
    out = np.full(len(src), np.nan, dtype=float)
    src_v = src.to_numpy(dtype=float)
    bmk_v = benchmark.to_numpy(dtype=float)
    # Accumulate from newest to oldest to preserve floating-point order.
    squared = src_v - bmk_v
    np.square(squared, out=squared)
    total = out[length - 1 :]
    total.fill(0.0)
    for lag in range(length):
        total += squared[length - 1 - lag : len(src) - lag]
    total /= length
    np.sqrt(total, out=total)
    return pd.Series(out, index=src.index, dtype=float)


def _system(src: pd.Series, a: int, b: int) -> pd.Series:
    vals = src.to_numpy(dtype=float)
    # Missing history and NaNs contribute -1. Each true comparison adds two.
    out = np.full(len(src), -float(b - a + 1))
    for lag in range(a, b + 1):
        wins = vals[lag:] > vals[: len(vals) - lag]
        np.add(out[lag:], 2.0, out=out[lag:], where=wins)
    return pd.Series(out, index=src.index, dtype=float)


def root_derivation_loop(
    close: pd.Series,
    volume: pd.Series,
    signal_mode: str = "Bollinger Bands",
    ma_benchmark_type_bb: str = "EMA",
    rmsd_length_bb: int = 20,
    rmsd_multp: float = 1.4,
    rmsd_multn: float = 1.0,
    ma_benchmark_type_fl: str = "ALMA",
    rmsd_length_fl: int = 10,
    loop_from: int = 10,
    loop_to: int = 60,
    threshold_long_fl: float = 23.0,
    threshold_short_fl: float = 3.0,
    threshold_long_combined: float = 0.0,
    threshold_short_combined: float = 0.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Root Deviation Loop | Lyro RS."""
    signal_mode = signal_mode.strip().title()
    if signal_mode not in {"Bollinger Bands", "For Loop", "Combined Signal"}:
        raise ValueError("signal_mode must be 'Bollinger Bands', 'For Loop', or 'Combined Signal'")

    rmsd_length_bb = max(int(rmsd_length_bb), 1)
    rmsd_length_fl = max(int(rmsd_length_fl), 1)
    loop_from = max(int(loop_from), 0)
    loop_to = max(int(loop_to), loop_from)
    rmsd_multp = float(rmsd_multp)
    rmsd_multn = float(rmsd_multn)
    threshold_long_fl = float(threshold_long_fl)
    threshold_short_fl = float(threshold_short_fl)
    threshold_long_combined = min(max(float(threshold_long_combined), 0.0), 1.0)
    threshold_short_combined = min(max(float(threshold_short_combined), -1.0), 0.0)
    offset = get_offset(offset)

    min_period = max(rmsd_length_bb, rmsd_length_fl, loop_to + 2) + 2
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    if close is None or volume is None:
        return None

    avg_bb = _ma_switch(close, volume, rmsd_length_bb, ma_benchmark_type_bb)
    avg_fl = _ma_switch(close, volume, rmsd_length_fl, ma_benchmark_type_fl)

    rmsd_value = _rmsd(close, avg_bb, rmsd_length_bb)
    rmsd2 = _rmsd(close, avg_fl, rmsd_length_fl)

    bb_positive_band = avg_bb + (rmsd_value * rmsd_multp)
    bb_negative_band = avg_bb - (rmsd_value * rmsd_multn)

    num = _ma_switch(close * rmsd2, volume, rmsd_length_fl, ma_benchmark_type_fl)
    den = _ma_switch(rmsd2, volume, rmsd_length_fl, ma_benchmark_type_fl).replace(0.0, np.nan)
    rmsd_w_src = num / den
    rmsd_fl = _system(rmsd_w_src, loop_from, loop_to)

    bb_cross_up = (close > bb_positive_band) & (close.shift(1) <= bb_positive_band.shift(1))
    bb_cross_dn = (close < bb_negative_band) & (close.shift(1) >= bb_negative_band.shift(1))

    fl_cross_up = (rmsd_fl > threshold_long_fl) & (rmsd_fl.shift(1) <= threshold_long_fl)
    fl_cross_dn = (rmsd_fl < threshold_short_fl) & (rmsd_fl.shift(1) >= threshold_short_fl)

    n = len(close)
    bb_score_vals = np.zeros(n, dtype=int)
    fl_score_vals = np.zeros(n, dtype=int)
    combined_vals = np.zeros(n, dtype=int)
    score_vals = np.zeros(n, dtype=int)

    bb_state = 0
    fl_state = 0
    combined_state = 0
    score_state = 0

    for i in range(n):
        if bool(bb_cross_up.iat[i]):
            bb_state = 1
        elif bool(bb_cross_dn.iat[i]):
            bb_state = -1

        if bool(fl_cross_up.iat[i]):
            fl_state = 1
        elif bool(fl_cross_dn.iat[i]):
            fl_state = -1

        c_signal_i = (bb_state + fl_state) / 2.0
        prev_c_signal = ((bb_score_vals[i - 1] + fl_score_vals[i - 1]) / 2.0) if i > 0 else 0.0
        c_cross_up = (
            c_signal_i > threshold_long_combined and prev_c_signal <= threshold_long_combined
        )
        c_cross_dn = (
            c_signal_i < threshold_short_combined and prev_c_signal >= threshold_short_combined
        )

        if c_cross_up:
            combined_state = 1
        elif c_cross_dn:
            combined_state = -1

        if signal_mode == "Bollinger Bands":
            if bool(bb_cross_up.iat[i]):
                score_state = 1
            elif bool(bb_cross_dn.iat[i]):
                score_state = -1
        elif signal_mode == "For Loop":
            if bool(fl_cross_up.iat[i]):
                score_state = 1
            elif bool(fl_cross_dn.iat[i]):
                score_state = -1
        else:
            if c_cross_up:
                score_state = 1
            elif c_cross_dn:
                score_state = -1

        bb_score_vals[i] = bb_state
        fl_score_vals[i] = fl_state
        combined_vals[i] = combined_state
        score_vals[i] = score_state

    bb_score = pd.Series(bb_score_vals, index=close.index, dtype=int)
    fl_score = pd.Series(fl_score_vals, index=close.index, dtype=int)
    combined_signal = pd.Series(combined_vals, index=close.index, dtype=int)
    score = pd.Series(score_vals, index=close.index, dtype=int)
    c_signal = (bb_score + fl_score) / 2.0

    long_signal = ((score > 0) & (score.shift(1) <= 0)).astype(int)
    short_signal = ((score < 0) & (score.shift(1) >= 0)).astype(int)

    suffix = (
        f"{signal_mode.lower().replace(' ', '_')}_{rmsd_length_bb}_{_fmt(rmsd_multp)}_{_fmt(rmsd_multn)}_"
        f"{rmsd_length_fl}_{loop_from}_{loop_to}"
    )
    result = pd.DataFrame(
        {
            f"rdl_score_{suffix}": score,
            f"rdl_bb_score_{suffix}": bb_score,
            f"rdl_fl_score_{suffix}": fl_score,
            f"rdl_combined_signal_{suffix}": combined_signal,
            f"rdl_c_signal_{suffix}": c_signal,
            f"rdl_bb_upper_{suffix}": bb_positive_band,
            f"rdl_bb_basis_{suffix}": avg_bb,
            f"rdl_bb_lower_{suffix}": bb_negative_band,
            f"rdl_fl_value_{suffix}": rmsd_fl,
            f"rdl_fl_threshold_long_{suffix}": pd.Series(
                threshold_long_fl, index=close.index, dtype=float
            ),
            f"rdl_fl_threshold_short_{suffix}": pd.Series(
                threshold_short_fl, index=close.index, dtype=float
            ),
            f"rdl_long_signal_{suffix}": long_signal,
            f"rdl_short_signal_{suffix}": short_signal,
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    return finalize_dataframe(result, offset=offset, fillna=fillna)


root_derivation_loop.__doc__ = """
Name:
    Root Deviation Loop | Lyro RS

Description:
    Pine Script conversion of "Root Deviation Loop | Lyro RS".
        The indicator combines an RMSD-Bollinger regime, an RMSD For-Loop regime,
        and a Combined Signal mode to produce persistent long/short trend states.

        Key Features:
        - RMSD envelope around selectable moving-average benchmark
        - For-Loop trend pressure score from RMSD-weighted source
        - Three signal modes: Bollinger Bands, For Loop, Combined Signal
        - Persistent state scoring with crossover-triggered long/short flips

        Based on TradingView script:
        "Root Deviation Loop | Lyro RS"

Formula:
    - avg_bb = MA(source, rmsd_length_bb), rmsd_value = RMSD(source, avg_bb, rmsd_length_bb)
        - bb_upper/lower = avg_bb +/- rmsd_value * multipliers
        - rmsd_w_src = MA(source * rmsd2, rmsd_length_fl) / MA(rmsd2, rmsd_length_fl)
        where rmsd2 = RMSD(source, avg_fl, rmsd_length_fl)
        - rmsd_fl = sum_{i=loop_from..loop_to}(+1 if rmsd_w_src > rmsd_w_src[i] else -1)
        - bb_score / fl_score / combined_signal update on crossover events
        - score follows selected signal mode and persists between events

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.root_derivation_loop. See Description and
    More info for background and references.

Availability:
    Leading missing rows on the default reference input: 0
    (rdl_score_bollinger_bands_20_1.4_1_10_10_60,
    rdl_bb_score_bollinger_bands_20_1.4_1_10_10_60,
    rdl_fl_score_bollinger_bands_20_1.4_1_10_10_60,
    rdl_combined_signal_bollinger_bands_20_1.4_1_10_10_60,
    rdl_c_signal_bollinger_bands_20_1.4_1_10_10_60,
    rdl_bb_basis_bollinger_bands_20_1.4_1_10_10_60,
    rdl_fl_value_bollinger_bands_20_1.4_1_10_10_60,
    rdl_fl_threshold_long_bollinger_bands_20_1.4_1_10_10_60,
    rdl_fl_threshold_short_bollinger_bands_20_1.4_1_10_10_60,
    rdl_long_signal_bollinger_bands_20_1.4_1_10_10_60,
    rdl_short_signal_bollinger_bands_20_1.4_1_10_10_60); 19
    (rdl_bb_upper_bollinger_bands_20_1.4_1_10_10_60,
    rdl_bb_lower_bollinger_bands_20_1.4_1_10_10_60).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - signal_mode (str): Used in signal_mode.strip(). Default is 'Bollinger Bands'.
    - ma_benchmark_type_bb (str): Used in _ma_switch(close, volume, rmsd_length_bb, ma_benchmark_type_bb). Default is 'EMA'.
    - rmsd_length_bb (int): Used in max(int(rmsd_length_bb), 1). Default is 20.
    - rmsd_multp (float): Used in _fmt(rmsd_multp). Default is 1.4.
    - rmsd_multn (float): Used in _fmt(rmsd_multn). Default is 1.0.
    - ma_benchmark_type_fl (str): Used in _ma_switch(close, volume, rmsd_length_fl, ma_benchmark_type_fl). Default is 'ALMA'.
    - rmsd_length_fl (int): Used in max(int(rmsd_length_fl), 1). Default is 10.
    - loop_from (int): Used in max(int(loop_from), 0). Default is 10.
    - loop_to (int): Used in loop_to + 2. Default is 60.
    - threshold_long_fl (float): Used in rmsd_fl > threshold_long_fl. Default is 23.0.
    - threshold_short_fl (float): Used in rmsd_fl < threshold_short_fl. Default is 3.0.
    - threshold_long_combined (float): Used in c_signal_i > threshold_long_combined. Default is 0.0.
    - threshold_short_combined (float): Used in c_signal_i < threshold_short_combined. Default is 0.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``rdl_score_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_bb_score_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_fl_score_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_combined_signal_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_c_signal_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_bb_upper_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_bb_basis_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_bb_lower_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_fl_value_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_fl_threshold_long_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_fl_threshold_short_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_long_signal_bollinger_bands_20_1.4_1_10_10_60``, ``rdl_short_signal_bollinger_bands_20_1.4_1_10_10_60``.

Column meaning + practical usage:
    rdl_score_bollinger_bands_20_1.4_1_10_10_60:
        rdl score bollinger bands (Root Deviation Loop | Lyro RS). Access this field with
        result['rdl_score_bollinger_bands_20_1.4_1_10_10_60'].
    rdl_bb_score_bollinger_bands_20_1.4_1_10_10_60:
        rdl bb score bollinger bands (Root Deviation Loop | Lyro RS). Access this field with
        result['rdl_bb_score_bollinger_bands_20_1.4_1_10_10_60'].
    rdl_fl_score_bollinger_bands_20_1.4_1_10_10_60:
        rdl fl score bollinger bands (Root Deviation Loop | Lyro RS). Access this field with
        result['rdl_fl_score_bollinger_bands_20_1.4_1_10_10_60'].
    rdl_combined_signal_bollinger_bands_20_1.4_1_10_10_60:
        rdl combined signal bollinger bands (Root Deviation Loop | Lyro RS). Access this field
        with result['rdl_combined_signal_bollinger_bands_20_1.4_1_10_10_60'].
    rdl_c_signal_bollinger_bands_20_1.4_1_10_10_60:
        rdl c signal bollinger bands (Root Deviation Loop | Lyro RS). Access this field with
        result['rdl_c_signal_bollinger_bands_20_1.4_1_10_10_60'].
    rdl_bb_upper_bollinger_bands_20_1.4_1_10_10_60:
        rdl bb upper bollinger bands (Root Deviation Loop | Lyro RS). Access this field with
        result['rdl_bb_upper_bollinger_bands_20_1.4_1_10_10_60'].
    rdl_bb_basis_bollinger_bands_20_1.4_1_10_10_60:
        rdl bb basis bollinger bands (Root Deviation Loop | Lyro RS). Access this field with
        result['rdl_bb_basis_bollinger_bands_20_1.4_1_10_10_60'].
    rdl_bb_lower_bollinger_bands_20_1.4_1_10_10_60:
        rdl bb lower bollinger bands (Root Deviation Loop | Lyro RS). Access this field with
        result['rdl_bb_lower_bollinger_bands_20_1.4_1_10_10_60'].
    rdl_fl_value_bollinger_bands_20_1.4_1_10_10_60:
        rdl fl value bollinger bands (Root Deviation Loop | Lyro RS). Access this field with
        result['rdl_fl_value_bollinger_bands_20_1.4_1_10_10_60'].
    rdl_fl_threshold_long_bollinger_bands_20_1.4_1_10_10_60:
        rdl fl threshold long bollinger bands (Root Deviation Loop | Lyro RS). Access this field
        with result['rdl_fl_threshold_long_bollinger_bands_20_1.4_1_10_10_60'].
    rdl_fl_threshold_short_bollinger_bands_20_1.4_1_10_10_60:
        rdl fl threshold short bollinger bands (Root Deviation Loop | Lyro RS). Access this
        field with result['rdl_fl_threshold_short_bollinger_bands_20_1.4_1_10_10_60'].
    rdl_long_signal_bollinger_bands_20_1.4_1_10_10_60:
        rdl long signal bollinger bands (Root Deviation Loop | Lyro RS). Access this field with
        result['rdl_long_signal_bollinger_bands_20_1.4_1_10_10_60'].
    rdl_short_signal_bollinger_bands_20_1.4_1_10_10_60:
        rdl short signal bollinger bands (Root Deviation Loop | Lyro RS). Access this field with
        result['rdl_short_signal_bollinger_bands_20_1.4_1_10_10_60'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['rdl_score_bollinger_bands_20_1.4_1_10_10_60', 'rdl_bb_score_bollinger_bands_20_1.4_1_10_10_60', 'rdl_fl_score_bollinger_bands_20_1.4_1_10_10_60', 'rdl_combined_signal_bollinger_bands_20_1.4_1_10_10_60', 'rdl_c_signal_bollinger_bands_20_1.4_1_10_10_60', 'rdl_bb_upper_bollinger_bands_20_1.4_1_10_10_60', 'rdl_bb_basis_bollinger_bands_20_1.4_1_10_10_60', 'rdl_bb_lower_bollinger_bands_20_1.4_1_10_10_60', 'rdl_fl_value_bollinger_bands_20_1.4_1_10_10_60', 'rdl_fl_threshold_long_bollinger_bands_20_1.4_1_10_10_60', 'rdl_fl_threshold_short_bollinger_bands_20_1.4_1_10_10_60', 'rdl_long_signal_bollinger_bands_20_1.4_1_10_10_60', 'rdl_short_signal_bollinger_bands_20_1.4_1_10_10_60']
    df[columns] = bta.root_derivation_loop(df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.root_derivation_loop(df['close'], df['volume'])
    df['custom_rdl_score_bollinger_bands_20_1.4_1_10_10_60'] = result['rdl_score_bollinger_bands_20_1.4_1_10_10_60']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.root_derivation_loop(df['close'], df['volume']).add_prefix('root_derivation_loop_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'rdl_bb_upper_bollinger_bands_20_1.4_1_10_10_60', 'rdl_bb_lower_bollinger_bands_20_1.4_1_10_10_60']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.root_derivation_loop()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("root_derivation_loop", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    - Pine logic from: interesting_pinescripts/root_derivation_loop.pine
        Remark:
        The original Pine script imports `LyroRS/LMAs/1` for moving-average calculations.
        This Python port reproduces the logic with local approximations of those MA variants.
        Small numeric differences can occur (notably in `rdl_fl_value`) when the imported
        TradingView library's internals differ from the local implementation.
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["root_derivation_loop"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
