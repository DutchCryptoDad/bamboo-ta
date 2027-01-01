"""Bamboo TA calculations for support and resistance zones."""

# -*- coding: utf-8 -*-
# support_and_resistance_zones.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def _fmt(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def _pivot_high(series: pd.Series, length: int) -> pd.Series:
    center = series.shift(length)
    max_window = series.rolling(window=(2 * length) + 1, center=True).max()
    return center.where(center.eq(max_window.shift(length)))


def _pivot_low(series: pd.Series, length: int) -> pd.Series:
    center = series.shift(length)
    min_window = series.rolling(window=(2 * length) + 1, center=True).min()
    return center.where(center.eq(min_window.shift(length)))


def _check_break(zone: dict, price_close: float) -> bool:
    if zone["is_support"]:
        return price_close < zone["bottom"]
    return price_close > zone["top"]


def _merge_zones(zones: list[dict], max_height: float) -> None:
    i = 0
    while i < len(zones):
        z1 = zones[i]
        j = i + 1
        merged = False
        while j < len(zones):
            z2 = zones[j]
            overlap = not (z1["bottom"] > z2["top"] or z1["top"] < z2["bottom"])
            if overlap:
                z1["top"] = max(z1["top"], z2["top"])
                z1["bottom"] = min(z1["bottom"], z2["bottom"])
                z1["test_count"] += z2["test_count"]
                z1["merge_count"] += z2["merge_count"] + 1
                z1["start_index"] = min(z1["start_index"], z2["start_index"])
                zones.pop(j)
                merged = True
            else:
                j += 1

        if (z1["top"] - z1["bottom"]) > max_height:
            zones.pop(i)
            continue
        if merged:
            continue
        i += 1


def _manage_zones(
    zones: list[dict],
    price: float,
    is_support: bool,
    width: float,
    start_index: int,
    max_active_zones: int,
) -> bool:
    for z in zones:
        if z["bottom"] <= price <= z["top"]:
            z["test_count"] += 1
            return False

    if is_support:
        top = price + (width / 2.0)
        bottom = price - width
    else:
        top = price + width
        bottom = price - (width / 2.0)

    zones.insert(
        0,
        {
            "top": float(top),
            "bottom": float(bottom),
            "test_count": 1,
            "is_support": bool(is_support),
            "start_index": int(max(start_index, 0)),
            "merge_count": 0,
        },
    )

    if len(zones) > max_active_zones:
        zones.pop()

    return True


def support_and_resistance_zones(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    pivot_lookback: int = 10,
    zone_width_mult: float = 2.0,
    min_tests: int = 2,
    max_active_zones: int = 10,
    max_zone_height_mult: float = 10.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Support & Resistance Zones Strength Classifier [LuxAlgo]."""
    pivot_lookback = max(int(pivot_lookback), 2)
    zone_width_mult = max(float(zone_width_mult), 0.1)
    min_tests = max(int(min_tests), 1)
    max_active_zones = min(max(int(max_active_zones), 1), 50)
    max_zone_height_mult = max(float(max_zone_height_mult), 1.0)
    offset = get_offset(offset)

    min_period = (2 * pivot_lookback) + 3
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)

    if high is None or low is None or close is None:
        return None

    ph = _pivot_high(high, pivot_lookback)
    pl = _pivot_low(low, pivot_lookback)

    # Pine: dist = ta.cum(abs(high-low)) / (bar_index+1)
    dist = (high - low).abs().cumsum() / pd.Series(np.arange(len(close)) + 1, index=close.index)
    zone_width = dist.fillna(close * 0.01) * zone_width_mult
    max_zone_height = dist * max_zone_height_mult

    support_zones: list[dict] = []
    resistance_zones: list[dict] = []

    n = len(close)
    sup_top_vals = np.full(n, np.nan, dtype=float)
    sup_bot_vals = np.full(n, np.nan, dtype=float)
    res_top_vals = np.full(n, np.nan, dtype=float)
    res_bot_vals = np.full(n, np.nan, dtype=float)
    sup_tests_vals = np.full(n, np.nan, dtype=float)
    res_tests_vals = np.full(n, np.nan, dtype=float)
    sup_count_vals = np.zeros(n, dtype=int)
    res_count_vals = np.zeros(n, dtype=int)
    new_sup_vals = np.zeros(n, dtype=int)
    new_res_vals = np.zeros(n, dtype=int)
    break_sup_vals = np.zeros(n, dtype=int)
    break_res_vals = np.zeros(n, dtype=int)

    zone_width_values = zone_width.to_numpy()
    close_values = close.to_numpy()
    max_zone_height_values = max_zone_height.to_numpy()
    ph_values = ph.to_numpy()
    pl_values = pl.to_numpy()
    for i in range(n):
        width_i = (
            float(zone_width_values[i])
            if pd.notna(zone_width_values[i])
            else float(close_values[i] * 0.01)
        )
        max_height_i = (
            float(max_zone_height_values[i])
            if pd.notna(max_zone_height_values[i])
            else float("inf")
        )

        if pd.notna(ph_values[i]):
            created = _manage_zones(
                resistance_zones,
                float(ph_values[i]),
                False,
                width_i,
                i - pivot_lookback,
                max_active_zones,
            )
            new_res_vals[i] = int(created)
            _merge_zones(resistance_zones, max_height_i)

        if pd.notna(pl_values[i]):
            created = _manage_zones(
                support_zones,
                float(pl_values[i]),
                True,
                width_i,
                i - pivot_lookback,
                max_active_zones,
            )
            new_sup_vals[i] = int(created)
            _merge_zones(support_zones, max_height_i)

        close_i = float(close_values[i])
        j = len(support_zones) - 1
        while j >= 0:
            if _check_break(support_zones[j], close_i):
                break_sup_vals[i] = 1
                support_zones.pop(j)
            j -= 1

        j = len(resistance_zones) - 1
        while j >= 0:
            if _check_break(resistance_zones[j], close_i):
                break_res_vals[i] = 1
                resistance_zones.pop(j)
            j -= 1

        sup_count_vals[i] = len(support_zones)
        res_count_vals[i] = len(resistance_zones)

        if support_zones:
            z = support_zones[0]
            sup_top_vals[i] = z["top"]
            sup_bot_vals[i] = z["bottom"]
            sup_tests_vals[i] = z["test_count"]
        if resistance_zones:
            z = resistance_zones[0]
            res_top_vals[i] = z["top"]
            res_bot_vals[i] = z["bottom"]
            res_tests_vals[i] = z["test_count"]

    sup_tests = pd.Series(sup_tests_vals, index=close.index, dtype=float)
    res_tests = pd.Series(res_tests_vals, index=close.index, dtype=float)
    support_qualified = (sup_tests >= min_tests).astype(int)
    resistance_qualified = (res_tests >= min_tests).astype(int)

    suffix = f"{pivot_lookback}_{_fmt(zone_width_mult)}_{min_tests}_{max_active_zones}_{_fmt(max_zone_height_mult)}"
    result = pd.DataFrame(
        {
            f"srz_support_top_{suffix}": pd.Series(sup_top_vals, index=close.index, dtype=float),
            f"srz_support_bottom_{suffix}": pd.Series(sup_bot_vals, index=close.index, dtype=float),
            f"srz_resistance_top_{suffix}": pd.Series(res_top_vals, index=close.index, dtype=float),
            f"srz_resistance_bottom_{suffix}": pd.Series(
                res_bot_vals, index=close.index, dtype=float
            ),
            f"srz_support_tests_{suffix}": sup_tests,
            f"srz_resistance_tests_{suffix}": res_tests,
            f"srz_support_qualified_{suffix}": support_qualified,
            f"srz_resistance_qualified_{suffix}": resistance_qualified,
            f"srz_support_zone_count_{suffix}": pd.Series(
                sup_count_vals, index=close.index, dtype=int
            ),
            f"srz_resistance_zone_count_{suffix}": pd.Series(
                res_count_vals, index=close.index, dtype=int
            ),
            f"srz_new_support_zone_{suffix}": pd.Series(new_sup_vals, index=close.index, dtype=int),
            f"srz_new_resistance_zone_{suffix}": pd.Series(
                new_res_vals, index=close.index, dtype=int
            ),
            f"srz_support_break_{suffix}": pd.Series(break_sup_vals, index=close.index, dtype=int),
            f"srz_resistance_break_{suffix}": pd.Series(
                break_res_vals, index=close.index, dtype=int
            ),
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    return finalize_dataframe(result, offset=offset, fillna=fillna)


support_and_resistance_zones.__doc__ = """
Name:
    Support & Resistance Zones Strength Classifier [LuxAlgo]

Description:
    Pine Script conversion of LuxAlgo's support/resistance zone engine.
        It detects pivot highs/lows, builds dynamic-width zones, merges overlapping zones,
        removes broken zones, and tracks test-strength for active support/resistance areas.

        Key Features:
        - Pivot-based support and resistance zone creation
        - Dynamic zone width from cumulative average bar range
        - Overlap merge logic with max-height guard
        - Broken-zone invalidation using close-based break rules
        - Zone strength classification via test counts and minimum-tests threshold

        Based on TradingView script:
        "Support & Resistance Zones Strength Classifier [LuxAlgo]"

Formula:
    - dist = cumulative mean of abs(high - low)
        - zone_width = dist * zone_width_mult
        - resistance zone from pivot high: [ph - width/2, ph + width]
        - support zone from pivot low: [pl - width, pl + width/2]
        - Merge overlapping zones and sum test counts
        - Remove zone if close breaks support bottom or resistance top
        - Qualified zones satisfy test_count >= min_tests

Sources:
    Bamboo TA implementation in bamboo_ta.trend.support_and_resistance_zones. See Description
    and More info for background and references.

Availability:
    Leading missing rows on the default reference input: 34
    (srz_support_top_10_2_2_10_10, srz_support_bottom_10_2_2_10_10,
    srz_support_tests_10_2_2_10_10); 49 (srz_resistance_top_10_2_2_10_10,
    srz_resistance_bottom_10_2_2_10_10, srz_resistance_tests_10_2_2_10_10); 0
    (srz_support_qualified_10_2_2_10_10, srz_resistance_qualified_10_2_2_10_10,
    srz_support_zone_count_10_2_2_10_10, srz_resistance_zone_count_10_2_2_10_10,
    srz_new_support_zone_10_2_2_10_10, srz_new_resistance_zone_10_2_2_10_10,
    srz_support_break_10_2_2_10_10, srz_resistance_break_10_2_2_10_10).

Interpretation:
    Read srz_support_top_10_2_2_10_10 alongside srz_support_bottom_10_2_2_10_10 on the same
    row. The individual fields are described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - pivot_lookback (int): Used in 2 * pivot_lookback. Default is 10.
    - zone_width_mult (float): Used in _fmt(zone_width_mult). Default is 2.0.
    - min_tests (int): Used in max(int(min_tests), 1). Default is 2.
    - max_active_zones (int): Used in max(int(max_active_zones), 1). Default is 10.
    - max_zone_height_mult (float): Used in _fmt(max_zone_height_mult). Default is 10.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``srz_support_top_10_2_2_10_10``, ``srz_support_bottom_10_2_2_10_10``, ``srz_resistance_top_10_2_2_10_10``, ``srz_resistance_bottom_10_2_2_10_10``, ``srz_support_tests_10_2_2_10_10``, ``srz_resistance_tests_10_2_2_10_10``, ``srz_support_qualified_10_2_2_10_10``, ``srz_resistance_qualified_10_2_2_10_10``, ``srz_support_zone_count_10_2_2_10_10``, ``srz_resistance_zone_count_10_2_2_10_10``, ``srz_new_support_zone_10_2_2_10_10``, ``srz_new_resistance_zone_10_2_2_10_10``, ``srz_support_break_10_2_2_10_10``, ``srz_resistance_break_10_2_2_10_10``.

Column meaning + practical usage:
    srz_support_top_10_2_2_10_10:
        srz support top (Support & Resistance Zones Strength Classifier [LuxAlgo]). Access this
        field with result['srz_support_top_10_2_2_10_10'].
    srz_support_bottom_10_2_2_10_10:
        srz support bottom (Support & Resistance Zones Strength Classifier [LuxAlgo]). Access
        this field with result['srz_support_bottom_10_2_2_10_10'].
    srz_resistance_top_10_2_2_10_10:
        srz resistance top (Support & Resistance Zones Strength Classifier [LuxAlgo]). Access
        this field with result['srz_resistance_top_10_2_2_10_10'].
    srz_resistance_bottom_10_2_2_10_10:
        srz resistance bottom (Support & Resistance Zones Strength Classifier [LuxAlgo]). Access
        this field with result['srz_resistance_bottom_10_2_2_10_10'].
    srz_support_tests_10_2_2_10_10:
        srz support tests (Support & Resistance Zones Strength Classifier [LuxAlgo]). Access
        this field with result['srz_support_tests_10_2_2_10_10'].
    srz_resistance_tests_10_2_2_10_10:
        srz resistance tests (Support & Resistance Zones Strength Classifier [LuxAlgo]). Access
        this field with result['srz_resistance_tests_10_2_2_10_10'].
    srz_support_qualified_10_2_2_10_10:
        srz support qualified (Support & Resistance Zones Strength Classifier [LuxAlgo]). Access
        this field with result['srz_support_qualified_10_2_2_10_10'].
    srz_resistance_qualified_10_2_2_10_10:
        srz resistance qualified (Support & Resistance Zones Strength Classifier [LuxAlgo]).
        Access this field with result['srz_resistance_qualified_10_2_2_10_10'].
    srz_support_zone_count_10_2_2_10_10:
        srz support zone count (Support & Resistance Zones Strength Classifier [LuxAlgo]).
        Access this field with result['srz_support_zone_count_10_2_2_10_10'].
    srz_resistance_zone_count_10_2_2_10_10:
        srz resistance zone count (Support & Resistance Zones Strength Classifier [LuxAlgo]).
        Access this field with result['srz_resistance_zone_count_10_2_2_10_10'].
    srz_new_support_zone_10_2_2_10_10:
        srz new support zone (Support & Resistance Zones Strength Classifier [LuxAlgo]). Access
        this field with result['srz_new_support_zone_10_2_2_10_10'].
    srz_new_resistance_zone_10_2_2_10_10:
        srz new resistance zone (Support & Resistance Zones Strength Classifier [LuxAlgo]).
        Access this field with result['srz_new_resistance_zone_10_2_2_10_10'].
    srz_support_break_10_2_2_10_10:
        srz support break (Support & Resistance Zones Strength Classifier [LuxAlgo]). Access
        this field with result['srz_support_break_10_2_2_10_10'].
    srz_resistance_break_10_2_2_10_10:
        srz resistance break (Support & Resistance Zones Strength Classifier [LuxAlgo]). Access
        this field with result['srz_resistance_break_10_2_2_10_10'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['srz_support_top_10_2_2_10_10', 'srz_support_bottom_10_2_2_10_10', 'srz_resistance_top_10_2_2_10_10', 'srz_resistance_bottom_10_2_2_10_10', 'srz_support_tests_10_2_2_10_10', 'srz_resistance_tests_10_2_2_10_10', 'srz_support_qualified_10_2_2_10_10', 'srz_resistance_qualified_10_2_2_10_10', 'srz_support_zone_count_10_2_2_10_10', 'srz_resistance_zone_count_10_2_2_10_10', 'srz_new_support_zone_10_2_2_10_10', 'srz_new_resistance_zone_10_2_2_10_10', 'srz_support_break_10_2_2_10_10', 'srz_resistance_break_10_2_2_10_10']
    df[columns] = bta.support_and_resistance_zones(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.support_and_resistance_zones(df['high'], df['low'], df['close'])
    df['custom_srz_support_top_10_2_2_10_10'] = result['srz_support_top_10_2_2_10_10']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.support_and_resistance_zones(df['high'], df['low'], df['close']).add_prefix('support_and_resistance_zones_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'srz_support_top_10_2_2_10_10']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.support_and_resistance_zones()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("support_and_resistance_zones", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    - Pine logic from: interesting_pinescripts/support_and_resistance_zones.pine
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["support_and_resistance_zones"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
