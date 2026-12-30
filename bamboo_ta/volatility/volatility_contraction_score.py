"""Bamboo TA calculations for volatility contraction score."""

# -*- coding: utf-8 -*-
# volatility_contraction_score.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    calculate_ema,
    calculate_sma,
    calculate_stdev,
    finalize_dataframe,
    get_offset,
    verify_series,
)


def _fmt(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def _true_range(high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
    prev_close = close.shift(1)
    tr = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    # Pine ta.tr(true) falls back to high-low when prev close is not available.
    return tr.where(prev_close.notna(), high - low)


def _rolling_percentrank(series: pd.Series, length: int) -> pd.Series:
    def _last_rank(window: np.ndarray) -> float:
        if len(window) == 0:
            return np.nan
        s = pd.Series(window)
        return float((s.rank(pct=True).iloc[-1]) * 100.0)

    return series.rolling(window=length, min_periods=length).apply(_last_rank, raw=True)


def volatility_contraction_score(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    len_short: int = 13,
    len_long: int = 63,
    len_vol: int = 50,
    sensitivity: float = 2.0,
    trend_penalty_weight: float = 1.0,
    hl_lookback: int = 63,
    penalty_factor: float = 0.75,
    bonus_max: int = 15,
    scr_vol_len: int = 50,
    rs_len: int = 21,
    adr_len: int = 20,
    benchmark_close: pd.Series | None = None,
    market_cap_basic: pd.Series | None = None,
    shares_outstanding: pd.Series | float | None = None,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Volatility Contraction Score."""
    len_short = max(int(len_short), 3)
    len_long = max(int(len_long), 20)
    len_vol = max(int(len_vol), 10)
    sensitivity = float(sensitivity)
    trend_penalty_weight = min(max(float(trend_penalty_weight), 0.0), 5.0)
    hl_lookback = max(int(hl_lookback), 20)
    penalty_factor = min(max(float(penalty_factor), 0.0), 1.0)
    bonus_max = min(max(int(bonus_max), 5), 30)
    scr_vol_len = max(int(scr_vol_len), 10)
    rs_len = max(int(rs_len), 1)
    adr_len = max(int(adr_len), 1)
    offset = get_offset(offset)

    min_period = max(len_long, len_vol, hl_lookback, scr_vol_len, rs_len, adr_len) + len_short + 2
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    benchmark_close = (
        verify_series(benchmark_close, min_period) if benchmark_close is not None else None
    )
    market_cap_basic = (
        verify_series(market_cap_basic, min_period) if market_cap_basic is not None else None
    )

    if high is None or low is None or close is None or volume is None:
        return None

    tr_val = _true_range(high, low, close)

    # Pine uses dynamic min(bar_count, length) for these core windows.
    tr_short = tr_val.rolling(window=len_short, min_periods=1).mean()
    tr_long_avg = tr_val.rolling(window=len_long, min_periods=1).mean()
    ratio_atr = tr_short / tr_long_avg.clip(lower=1e-6)

    std_short = close.rolling(window=len_short, min_periods=1).std(ddof=0)
    std_long_avg = close.rolling(window=len_long, min_periods=1).std(ddof=0)
    ratio_std = std_short / std_long_avg.clip(lower=1e-6)

    vol_avg = volume.rolling(window=len_vol, min_periods=1).mean()
    vol_short_avg = volume.rolling(window=5, min_periods=1).mean()
    vol_ratio = vol_short_avg / vol_avg.clip(lower=1.0)

    net_change = (close - close.shift(len_short)).abs()
    total_travel = tr_val.rolling(window=len_short, min_periods=1).sum()
    efficiency = net_change / total_travel.clip(lower=1e-6)
    trend_factor = (1.0 - (efficiency * trend_penalty_weight)).clip(lower=0.0)

    low_recent = low.rolling(window=len_short, min_periods=1).min()
    low_base = low.rolling(window=hl_lookback, min_periods=1).min().shift(len_short)
    has_history = (np.arange(len(close)) + 1 - len_short) > 0
    is_higher_low = pd.Series(
        np.where(has_history, low_recent >= low_base, True), index=close.index, dtype=bool
    )

    s_atr = (1.0 - ratio_atr.fillna(1.0)).clip(lower=0.0) * sensitivity
    s_std = (1.0 - ratio_std.fillna(1.0)).clip(lower=0.0) * sensitivity
    s_vol = (1.0 - vol_ratio.fillna(1.0)).clip(lower=0.0)
    raw_score = (s_atr * 0.4) + (s_std * 0.4) + (s_vol * 0.2)

    filtered_score = raw_score * trend_factor
    physics_score = (filtered_score * 100.0).clip(upper=100.0)
    smooth_physics = calculate_ema(physics_score, 3)

    is_tight = smooth_physics >= 70.0
    days_tight_vals = np.zeros(len(close), dtype=float)
    run = 0.0
    for i, tight in enumerate(is_tight.fillna(False).to_numpy()):
        run = run + 1.0 if tight else 0.0
        days_tight_vals[i] = run
    days_tight = pd.Series(days_tight_vals, index=close.index, dtype=float)

    weight_physics = (100.0 - bonus_max) / 100.0
    weighted_physics_score = smooth_physics * weight_physics
    consistency_score = days_tight.clip(upper=float(bonus_max))
    total_score = weighted_physics_score + consistency_score
    final_score = total_score.where(is_higher_low, total_score * penalty_factor).fillna(0.0)

    scr_vol_val = calculate_sma(volume, scr_vol_len)
    adr_pct = 100.0 * (calculate_sma(high / low.replace(0.0, np.nan), adr_len) - 1.0)

    if benchmark_close is not None:
        rs_rank = _rolling_percentrank(close / benchmark_close.replace(0.0, np.nan), rs_len)
    else:
        rs_rank = pd.Series(np.nan, index=close.index, dtype=float)

    if market_cap_basic is not None:
        market_cap = market_cap_basic.copy()
    elif shares_outstanding is not None:
        if isinstance(shares_outstanding, pd.Series):
            shares_series = shares_outstanding.reindex(close.index)
        else:
            shares_series = pd.Series(float(shares_outstanding), index=close.index, dtype=float)
        market_cap = shares_series * close
    else:
        market_cap = pd.Series(np.nan, index=close.index, dtype=float)

    suffix = (
        f"{len_short}_{len_long}_{len_vol}_{_fmt(sensitivity)}_{_fmt(trend_penalty_weight)}_"
        f"{hl_lookback}_{_fmt(penalty_factor)}_{bonus_max}"
    )
    result = pd.DataFrame(
        {
            f"vcs_score_{suffix}": final_score,
            f"vcs_avg_volume_{suffix}": scr_vol_val,
            f"vcs_market_cap_{suffix}": market_cap,
            f"vcs_adr_pct_{suffix}": adr_pct,
            f"vcs_rs_rank_{suffix}": rs_rank,
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    return finalize_dataframe(result, offset=offset, fillna=fillna)


volatility_contraction_score.__doc__ = """
Name:
    Volatility Contraction Score

Description:
    Pine Script conversion of "Volatility Contraction Score (VCS)".
        The indicator scores contraction quality by combining price compression,
        volatility stability, and volume contraction, then applies efficiency and
        structure-based penalties/bonuses to produce a 0-100 style contraction score.

        Key Features:
        - Core contraction score from ATR ratio, stdev ratio, and volume ratio
        - Efficiency-based trend penalty to reduce scores in directional expansion phases
        - Higher-low structure gate with configurable downside penalty
        - Consistency bonus from consecutive tight-score bars
        - Optional screener-style analytics (avg volume, ADR, RS rank, market cap proxy)

        Based on TradingView script:
        "Volatility Contraction Score"

Formula:
    - ratio_atr = SMA(TR, len_short) / SMA(TR, len_long)
        - ratio_std = STDEV(close, len_short) / STDEV(close, len_long)
        - ratio_vol = SMA(volume, 5) / SMA(volume, len_vol)
        - raw_score = 0.4 * s_atr + 0.4 * s_std + 0.2 * s_vol
        where s_x = max(0, 1 - ratio_x) (ATR and stdev scaled by sensitivity)
        - filtered_score = raw_score * trend_factor
        trend_factor = max(0, 1 - efficiency * trend_penalty_weight)
        - physics_score = min(100, filtered_score * 100), smooth with EMA(3)
        - final_score adds consistency bonus and applies structure penalty when no higher-low

Sources:
    Bamboo TA implementation in bamboo_ta.volatility.volatility_contraction_score. See
    Description and More info for background and references.

Availability:
    Leading missing rows on the default reference input: 0
    (vcs_score_13_63_50_2_1_63_0.75_15); 49 (vcs_avg_volume_13_63_50_2_1_63_0.75_15); 1200
    (vcs_market_cap_13_63_50_2_1_63_0.75_15, vcs_rs_rank_13_63_50_2_1_63_0.75_15); 19
    (vcs_adr_pct_13_63_50_2_1_63_0.75_15).

Interpretation:
    Read vcs_score_13_63_50_2_1_63_0.75_15 alongside vcs_avg_volume_13_63_50_2_1_63_0.75_15 on
    the same row. The individual fields are described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - len_short (int): Used in max(int(len_short), 3). Default is 13.
    - len_long (int): Used in max(int(len_long), 20). Default is 63.
    - len_vol (int): Used in max(int(len_vol), 10). Default is 50.
    - sensitivity (float): Used in _fmt(sensitivity). Default is 2.0.
    - trend_penalty_weight (float): Used in _fmt(trend_penalty_weight). Default is 1.0.
    - hl_lookback (int): Used in max(int(hl_lookback), 20). Default is 63.
    - penalty_factor (float): Used in _fmt(penalty_factor). Default is 0.75.
    - bonus_max (int): Used in 100.0 - bonus_max. Default is 15.
    - scr_vol_len (int): Used in max(int(scr_vol_len), 10). Default is 50.
    - rs_len (int): Used in max(int(rs_len), 1). Default is 21.
    - adr_len (int): Used in max(int(adr_len), 1). Default is 20.
    - benchmark_close (pandas.Series | None): Used in benchmark_close.replace(0.0, np.nan). Default is None.
    - market_cap_basic (pandas.Series | None): Used in market_cap_basic.copy(). Default is None.
    - shares_outstanding (pandas.Series | float | None): Used in shares_outstanding.reindex(close.index). Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``vcs_score_13_63_50_2_1_63_0.75_15``, ``vcs_avg_volume_13_63_50_2_1_63_0.75_15``, ``vcs_market_cap_13_63_50_2_1_63_0.75_15``, ``vcs_adr_pct_13_63_50_2_1_63_0.75_15``, ``vcs_rs_rank_13_63_50_2_1_63_0.75_15``.

Column meaning + practical usage:
    vcs_score_13_63_50_2_1_63_0.75_15:
        vcs score (Volatility Contraction Score). Access this field with
        result['vcs_score_13_63_50_2_1_63_0.75_15'].
    vcs_avg_volume_13_63_50_2_1_63_0.75_15:
        vcs avg volume (Volatility Contraction Score). Access this field with
        result['vcs_avg_volume_13_63_50_2_1_63_0.75_15'].
    vcs_market_cap_13_63_50_2_1_63_0.75_15:
        vcs market cap (Volatility Contraction Score). Access this field with
        result['vcs_market_cap_13_63_50_2_1_63_0.75_15'].
    vcs_adr_pct_13_63_50_2_1_63_0.75_15:
        vcs adr pct (Volatility Contraction Score). Access this field with
        result['vcs_adr_pct_13_63_50_2_1_63_0.75_15'].
    vcs_rs_rank_13_63_50_2_1_63_0.75_15:
        vcs rs rank (Volatility Contraction Score). Access this field with
        result['vcs_rs_rank_13_63_50_2_1_63_0.75_15'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['vcs_score_13_63_50_2_1_63_0.75_15', 'vcs_avg_volume_13_63_50_2_1_63_0.75_15', 'vcs_market_cap_13_63_50_2_1_63_0.75_15', 'vcs_adr_pct_13_63_50_2_1_63_0.75_15', 'vcs_rs_rank_13_63_50_2_1_63_0.75_15']
    df[columns] = bta.volatility_contraction_score(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.volatility_contraction_score(df['high'], df['low'], df['close'], df['volume'])
    df['custom_vcs_score_13_63_50_2_1_63_0.75_15'] = result['vcs_score_13_63_50_2_1_63_0.75_15']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.volatility_contraction_score(df['high'], df['low'], df['close'], df['volume']).add_prefix('volatility_contraction_score_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'vcs_score_13_63_50_2_1_63_0.75_15']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.volatility_contraction_score()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volatility_contraction_score", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    - Pine logic from: interesting_pinescripts/volatility_contraction_score.pine
        - Pine behavior references consulted through Context7 (TradingView Pine Script docs).
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["volatility_contraction_score"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
