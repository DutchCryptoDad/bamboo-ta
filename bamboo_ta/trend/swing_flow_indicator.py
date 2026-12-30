"""Bamboo TA calculations for swing flow indicator."""

# -*- coding: utf-8 -*-
# swing_flow_indicator.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    calculate_rma,
    crossover,
    crossunder,
    finalize_dataframe,
    get_offset,
    verify_series,
)


def _fmt(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def swing_flow_indicator(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    bands: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Swing Flow Indicator [ChartPrime]."""
    length = max(int(length), 1)
    bands = max(float(bands), 1.0)
    offset = get_offset(offset)

    min_period = max((length * 2) + 1, 200) + 2
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)

    if high is None or low is None or close is None:
        return None

    # Pine ta.pivothigh/ta.pivotlow(length, length): value appears on confirmation bar.
    pivot_hi_center = high.shift(length)
    window_hi = high.rolling(window=(2 * length) + 1, center=True).max()
    ph = pivot_hi_center.where(pivot_hi_center.eq(window_hi.shift(length)))

    pivot_lo_center = low.shift(length)
    window_lo = low.rolling(window=(2 * length) + 1, center=True).min()
    pl = pivot_lo_center.where(pivot_lo_center.eq(window_lo.shift(length)))

    n = len(close)
    h1_vals = np.full(n, np.nan, dtype=float)
    l1_vals = np.full(n, np.nan, dtype=float)
    h1_cur = np.nan
    l1_cur = np.nan
    ph_values = ph.to_numpy()
    high_values = high.to_numpy()
    pl_values = pl.to_numpy()
    low_values = low.to_numpy()
    for i in range(n):
        if pd.notna(ph_values[i]):
            h1_cur = float(high_values[i])  # Pine code sets current-bar high on pivot confirmation.
        if pd.notna(pl_values[i]):
            l1_cur = float(low_values[i])  # Pine code sets current-bar low on pivot confirmation.
        h1_vals[i] = h1_cur
        l1_vals[i] = l1_cur

    h1 = pd.Series(h1_vals, index=close.index, dtype=float)
    l1 = pd.Series(l1_vals, index=close.index, dtype=float)

    prev_close = close.shift(1)
    tr = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr = calculate_rma(tr, 200) * bands

    avg_hl = (h1 + l1) / 2.0
    mid = avg_hl.rolling(window=length).mean()
    upper = (mid + atr).rolling(window=length * 2).mean()
    lower = (mid - atr).rolling(window=length * 2).mean()

    cross_up = crossover(high, upper).fillna(False)
    cross_dn = crossunder(low, lower).fillna(False)

    trend_vals = np.full(n, np.nan, dtype=float)
    sig_up_vals = np.zeros(n, dtype=int)
    sig_dn_vals = np.zeros(n, dtype=int)
    trend_cur = np.nan
    cross_up_values = cross_up.to_numpy()
    cross_dn_values = cross_dn.to_numpy()
    for i in range(n):
        prev_trend = trend_cur
        if bool(cross_up_values[i]):
            trend_cur = 1.0
        elif bool(cross_dn_values[i]):
            trend_cur = 0.0

        trend_vals[i] = trend_cur
        sig_up_vals[i] = int(bool(cross_up_values[i]) and prev_trend != 1.0)
        sig_dn_vals[i] = int(bool(cross_dn_values[i]) and prev_trend != 0.0)

    trend = pd.Series(trend_vals, index=close.index, dtype=float)
    sig_up = pd.Series(sig_up_vals, index=close.index, dtype=int)
    sig_dn = pd.Series(sig_dn_vals, index=close.index, dtype=int)

    suffix = f"{length}_{_fmt(bands)}"
    result = pd.DataFrame(
        {
            f"sfi_upper_{suffix}": upper,
            f"sfi_mid_{suffix}": mid,
            f"sfi_lower_{suffix}": lower,
            f"sfi_trend_{suffix}": trend,
            f"sfi_sig_up_{suffix}": sig_up,
            f"sfi_sig_dn_{suffix}": sig_dn,
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    return finalize_dataframe(result, offset=offset, fillna=fillna)


swing_flow_indicator.__doc__ = """
Name:
    Swing Flow Indicator [ChartPrime]

Description:
    Pine Script conversion of "Swing Flow Indicator [ChartPrime]".
        The indicator builds a pivot-informed central flow line, wraps it with
        ATR-based bands, and flips trend state on band cross events.

        Key Features:
        - Confirmed pivot-high/pivot-low structure input (left=right=length)
        - Smoothed midline from persistent pivot anchors
        - ATR(200)-based envelope scaled by `bands`
        - Stateful trend regime switching on upper/lower band cross events
        - Up/down swing-flip signal flags

        Based on TradingView script:
        "Swing Flow Indicator [ChartPrime]"

Formula:
    - ph = pivot high confirmation with left/right = length
        - pl = pivot low confirmation with left/right = length
        - On pivot confirmations, persist:
        h1 := high (current bar), l1 := low (current bar)
        - mid = SMA(avg(h1, l1), length)
        - atr = ATR(200) * bands
        - upper = SMA(mid + atr, length * 2)
        - lower = SMA(mid - atr, length * 2)
        - trend:
        crossover(high, upper) -> 1 (bullish)
        crossunder(low, lower) -> 0 (bearish)
        else keep previous trend
        - sig_up/sig_dn fire on trend flips with their respective cross conditions

Sources:
    Bamboo TA implementation in bamboo_ta.trend.swing_flow_indicator. See Description and More
    info for background and references.

Availability:
    Leading missing rows on the default reference input: 218
    (sfi_upper_10_2, sfi_lower_10_2); 58 (sfi_mid_10_2); 223 (sfi_trend_10_2); 0
    (sfi_sig_up_10_2, sfi_sig_dn_10_2).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - bands (float): Used in _fmt(bands). Default is 2.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``sfi_upper_10_2``, ``sfi_mid_10_2``, ``sfi_lower_10_2``, ``sfi_trend_10_2``, ``sfi_sig_up_10_2``, ``sfi_sig_dn_10_2``.

Column meaning + practical usage:
    sfi_upper_10_2:
        Upper boundary. Compare the input with this level to identify excursions above the band.
    sfi_mid_10_2:
        Central reference line for measuring displacement within the channel.
    sfi_lower_10_2:
        Lower boundary. Compare the input with this level to identify excursions below the band.
    sfi_trend_10_2:
        sfi trend (Swing Flow Indicator [ChartPrime]). Access this field with
        result['sfi_trend_10_2'].
    sfi_sig_up_10_2:
        sfi sig up (Swing Flow Indicator [ChartPrime]). Access this field with
        result['sfi_sig_up_10_2'].
    sfi_sig_dn_10_2:
        sfi sig dn (Swing Flow Indicator [ChartPrime]). Access this field with
        result['sfi_sig_dn_10_2'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['sfi_upper_10_2', 'sfi_mid_10_2', 'sfi_lower_10_2', 'sfi_trend_10_2', 'sfi_sig_up_10_2', 'sfi_sig_dn_10_2']
    df[columns] = bta.swing_flow_indicator(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.swing_flow_indicator(df['high'], df['low'], df['close'])
    df['custom_sfi_upper_10_2'] = result['sfi_upper_10_2']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.swing_flow_indicator(df['high'], df['low'], df['close']).add_prefix('swing_flow_indicator_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'sfi_upper_10_2', 'sfi_lower_10_2']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.swing_flow_indicator()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("swing_flow_indicator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    - Pine logic from: interesting_pinescripts/swing_flow_indicator.pine
        - Pine behavior references consulted through Context7 (TradingView Pine Script docs).
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["swing_flow_indicator"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
