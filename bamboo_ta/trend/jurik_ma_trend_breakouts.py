"""Bamboo TA calculations for jurik ma trend breakouts."""

# -*- coding: utf-8 -*-
# jurik_ma_trend_breakouts.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def _fmt(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def _true_range(high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    return pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)


def _rma_seeded(series: pd.Series, length: int) -> pd.Series:
    out = pd.Series(np.nan, index=series.index, dtype=float)
    if length <= 0 or len(series) < length:
        return out
    out.iloc[length - 1] = series.iloc[:length].mean()
    out_values = out.to_numpy(copy=True)
    series_values = series.to_numpy()
    for i in range(length, len(series)):
        out_values[i] = (out_values[i - 1] * (length - 1) + series_values[i]) / length
    out.iloc[:] = out_values
    return out


def _pivothigh_tv(high: pd.Series, length: int) -> pd.Series:
    n = len(high)
    out = np.full(n, np.nan, dtype=float)
    vals = high.to_numpy(dtype=float)
    for i in range(2 * length, n):
        p = i - length
        window = vals[i - (2 * length) : i + 1]
        center = vals[p]
        if np.isnan(center) or np.isnan(window).any():
            continue
        if center == np.max(window):
            out[i] = center
    return pd.Series(out, index=high.index, dtype=float)


def _pivotlow_tv(low: pd.Series, length: int) -> pd.Series:
    n = len(low)
    out = np.full(n, np.nan, dtype=float)
    vals = low.to_numpy(dtype=float)
    for i in range(2 * length, n):
        p = i - length
        window = vals[i - (2 * length) : i + 1]
        center = vals[p]
        if np.isnan(center) or np.isnan(window).any():
            continue
        if center == np.min(window):
            out[i] = center
    return pd.Series(out, index=low.index, dtype=float)


def jurik_ma_trend_breakouts(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    ma_length: int = 9,
    ma_phase: float = 0.15,
    pivot_length: int = 4,
    atr_length: int = 200,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Jurik MA Trend Breakouts [BigBeluga]."""
    ma_length = max(int(ma_length), 1)
    ma_phase = float(ma_phase)
    pivot_length = max(int(pivot_length), 1)
    atr_length = max(int(atr_length), 1)
    offset = get_offset(offset)

    min_period = max((2 * pivot_length) + 3, atr_length + 2, ma_length + 4)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    if high is None or low is None or close is None:
        return None

    beta = 0.45 * (ma_length - 1) / (0.45 * (ma_length - 1) + 2.0)
    alpha = beta**ma_phase

    jma = np.full(len(close), np.nan, dtype=float)
    if len(close) > 0:
        jma[0] = float(close.iat[0])
    close_values = close.to_numpy()
    for i in range(1, len(close)):
        prev = jma[i - 1]
        jma[i] = (1.0 - alpha) * float(close_values[i]) + alpha * (prev if pd.notna(prev) else 0.0)
    jma = pd.Series(jma, index=close.index, dtype=float)

    trend_bool = (jma >= jma.shift(3)).fillna(False)
    trend_state = trend_bool.astype(int)  # 1 uptrend, 0 downtrend

    ph = _pivothigh_tv(high, pivot_length)
    pl = _pivotlow_tv(low, pivot_length)
    atr = _rma_seeded(_true_range(high, low, close), atr_length)

    n = len(close)
    upper_level_vals = np.full(n, np.nan, dtype=float)
    lower_level_vals = np.full(n, np.nan, dtype=float)
    break_up_vals = np.zeros(n, dtype=int)
    break_down_vals = np.zeros(n, dtype=int)

    h_val = np.nan
    h_idx = 0
    break_up_idx = 0
    l_val = np.nan
    l_idx = 0
    break_down_idx = 0

    upper_active = False
    lower_active = False
    upper_level = np.nan
    lower_level = np.nan

    trend_bool_values = trend_bool.to_numpy()
    ph_values = ph.to_numpy()
    pl_values = pl.to_numpy()
    atr_values = atr.to_numpy()
    for i in range(n):
        trend_i = bool(trend_bool_values[i])
        trend_prev = bool(trend_bool_values[i - 1]) if i > 0 else trend_i
        trend_change = i > 0 and trend_i != trend_prev

        ph_i = ph_values[i]
        pl_i = pl_values[i]
        atr_i = atr_values[i]
        close_i = close_values[i]

        if trend_i and (not upper_active):
            if (
                pd.notna(ph_i)
                and (h_idx > break_up_idx)
                and pd.notna(h_val)
                and pd.notna(atr_i)
                and abs(ph_i - h_val) < atr_i
            ):
                upper_active = True
                upper_level = float(ph_i)

        if trend_i and pd.notna(ph_i):
            h_val = float(ph_i)
            h_idx = i - pivot_length

        if trend_change:
            upper_active = False
            upper_level = np.nan

        if upper_active and pd.notna(upper_level) and close_i > upper_level:
            break_up_vals[i] = 1
            upper_active = False
            upper_level = np.nan
            break_up_idx = i

        if (not trend_i) and (not lower_active):
            if (
                pd.notna(pl_i)
                and (l_idx > break_down_idx)
                and pd.notna(l_val)
                and pd.notna(atr_i)
                and abs(pl_i - l_val) < atr_i
            ):
                lower_active = True
                lower_level = float(pl_i)

        if (not trend_i) and pd.notna(pl_i):
            l_val = float(pl_i)
            l_idx = i - pivot_length

        if trend_change:
            lower_active = False
            lower_level = np.nan

        if lower_active and pd.notna(lower_level) and close_i < lower_level:
            break_down_vals[i] = 1
            lower_active = False
            lower_level = np.nan
            break_down_idx = i

        upper_level_vals[i] = upper_level if upper_active else np.nan
        lower_level_vals[i] = lower_level if lower_active else np.nan

    suffix = f"{ma_length}_{_fmt(ma_phase)}_{pivot_length}_{atr_length}"
    result = pd.DataFrame(
        {
            f"jmtb_jma_{suffix}": jma,
            f"jmtb_trend_{suffix}": trend_state,
            f"jmtb_upper_breakout_level_{suffix}": pd.Series(
                upper_level_vals, index=close.index, dtype=float
            ),
            f"jmtb_lower_breakout_level_{suffix}": pd.Series(
                lower_level_vals, index=close.index, dtype=float
            ),
            f"jmtb_breakout_up_{suffix}": pd.Series(break_up_vals, index=close.index, dtype=int),
            f"jmtb_breakout_down_{suffix}": pd.Series(
                break_down_vals, index=close.index, dtype=int
            ),
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    return finalize_dataframe(result, offset=offset, fillna=fillna)


jurik_ma_trend_breakouts.__doc__ = """
Name:
    Jurik MA Trend Breakouts [BigBeluga]

Description:
    Pine Script conversion of "Jurik MA Trend Breakouts [BigBeluga]".
        It computes a Jurik-style recursive moving average, derives trend state from
        the JMA slope over 3 bars, detects paired pivots under ATR proximity, tracks
        active breakout levels, and emits breakout signals when price breaches them.

        Key Features:
        - Jurik-style MA baseline used by the original script (`JurikMA` function)
        - Trend regime from `jma >= jma[3]`
        - Pivot-high/pivot-low pairing with ATR(200) distance filter
        - Active upper/lower breakout levels and one-shot break signals

        Based on TradingView script:
        "Jurik MA Trend Breakouts [BigBeluga]"

Sources:
    Bamboo TA implementation in bamboo_ta.trend.jurik_ma_trend_breakouts. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    ma_length = max(int(ma_length), 1)
    ma_phase = float(ma_phase)
    pivot_length = max(int(pivot_length), 1)
    atr_length = max(int(atr_length), 1)
    min_period = max(2 * pivot_length + 3, atr_length + 2, ma_length + 4)
    beta = 0.45 * (ma_length - 1) / (0.45 * (ma_length - 1) + 2.0)
    alpha = beta ** ma_phase
    jma[0] = float(close.iat[0])

Availability:
    Leading missing rows on the default reference input: 0
    (jmtb_jma_9_0.15_4_200, jmtb_trend_9_0.15_4_200, jmtb_breakout_up_9_0.15_4_200,
    jmtb_breakout_down_9_0.15_4_200); 202 (jmtb_upper_breakout_level_9_0.15_4_200); 217
    (jmtb_lower_breakout_level_9_0.15_4_200).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - ma_length (int): MA window in bars. Default is 9.
    - ma_phase (float): Used in _fmt(ma_phase). Default is 0.15.
    - pivot_length (int): PIVOT window in bars. Default is 4.
    - atr_length (int): Window for average true range in bars. Default is 200.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``jmtb_jma_9_0.15_4_200``, ``jmtb_trend_9_0.15_4_200``, ``jmtb_upper_breakout_level_9_0.15_4_200``, ``jmtb_lower_breakout_level_9_0.15_4_200``, ``jmtb_breakout_up_9_0.15_4_200``, ``jmtb_breakout_down_9_0.15_4_200``.

Column meaning + practical usage:
    jmtb_jma_9_0.15_4_200:
        jmtb jma (Jurik MA Trend Breakouts [BigBeluga]). Access this field with
        result['jmtb_jma_9_0.15_4_200'].
    jmtb_trend_9_0.15_4_200:
        jmtb trend (Jurik MA Trend Breakouts [BigBeluga]). Access this field with
        result['jmtb_trend_9_0.15_4_200'].
    jmtb_upper_breakout_level_9_0.15_4_200:
        jmtb upper breakout level (Jurik MA Trend Breakouts [BigBeluga]). Access this field with
        result['jmtb_upper_breakout_level_9_0.15_4_200'].
    jmtb_lower_breakout_level_9_0.15_4_200:
        jmtb lower breakout level (Jurik MA Trend Breakouts [BigBeluga]). Access this field with
        result['jmtb_lower_breakout_level_9_0.15_4_200'].
    jmtb_breakout_up_9_0.15_4_200:
        jmtb breakout up (Jurik MA Trend Breakouts [BigBeluga]). Access this field with
        result['jmtb_breakout_up_9_0.15_4_200'].
    jmtb_breakout_down_9_0.15_4_200:
        jmtb breakout down (Jurik MA Trend Breakouts [BigBeluga]). Access this field with
        result['jmtb_breakout_down_9_0.15_4_200'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['jmtb_jma_9_0.15_4_200', 'jmtb_trend_9_0.15_4_200', 'jmtb_upper_breakout_level_9_0.15_4_200', 'jmtb_lower_breakout_level_9_0.15_4_200', 'jmtb_breakout_up_9_0.15_4_200', 'jmtb_breakout_down_9_0.15_4_200']
    df[columns] = bta.jurik_ma_trend_breakouts(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.jurik_ma_trend_breakouts(df['high'], df['low'], df['close'])
    df['custom_jmtb_jma_9_0.15_4_200'] = result['jmtb_jma_9_0.15_4_200']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.jurik_ma_trend_breakouts(df['high'], df['low'], df['close']).add_prefix('jurik_ma_trend_breakouts_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'jmtb_upper_breakout_level_9_0.15_4_200', 'jmtb_lower_breakout_level_9_0.15_4_200']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.jurik_ma_trend_breakouts()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("jurik_ma_trend_breakouts", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    - Pine logic from: interesting_pinescripts/jurik_ma_trend_breakouts.pine
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["jurik_ma_trend_breakouts"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
