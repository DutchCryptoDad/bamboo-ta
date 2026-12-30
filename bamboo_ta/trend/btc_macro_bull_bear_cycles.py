"""Bamboo TA calculations for btc macro bull bear cycles."""

# -*- coding: utf-8 -*-
# btc_macro_bull_bear_cycles.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def _resolve_time_index(
    close: pd.Series,
    time: pd.Series | None,
    start_date: str,
) -> pd.Series:
    """Resolve per-row timestamps used for regime evaluation."""

    def _coerce_datetime(values) -> pd.DatetimeIndex:
        if pd.api.types.is_datetime64_any_dtype(values):
            return pd.to_datetime(values, utc=True, errors="coerce")
        numeric = pd.to_numeric(values, errors="coerce")
        valid = numeric.dropna()
        if not valid.empty and (valid.size / len(numeric)) > 0.8:
            # Numeric timestamp with unit inference (s/ms/us/ns)
            max_abs = valid.abs().max()
            if max_abs >= 1e17:
                unit = "ns"
            elif max_abs >= 1e14:
                unit = "us"
            elif max_abs >= 1e11:
                unit = "ms"
            else:
                unit = "s"
            return pd.to_datetime(numeric, utc=True, errors="coerce", unit=unit)

        return pd.to_datetime(values, utc=True, errors="coerce")

    if time is not None:
        time_series = _coerce_datetime(time)
        valid_ratio = (
            float(time_series.notna().sum()) / len(time_series) if len(time_series) else 0.0
        )
        start_ts = pd.Timestamp(start_date, tz="UTC")
        latest = time_series.max() if len(time_series) else pd.NaT
        plausible = pd.notna(latest) and latest >= (start_ts - pd.to_timedelta(1, unit="D"))
        if len(time_series) == len(close) and valid_ratio > 0.8 and plausible:
            return pd.Series(time_series, index=close.index)

    if isinstance(close.index, pd.DatetimeIndex):
        return pd.Series(_coerce_datetime(close.index), index=close.index)

    synthetic = pd.date_range(
        start=pd.Timestamp(start_date, tz="UTC"),
        periods=len(close),
        freq="D",
    )
    return pd.Series(synthetic, index=close.index)


def btc_macro_bull_bear_cycles(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    time: pd.Series | None = None,
    start_date: str = "2017-10-01",
    peak1_date: str = "2017-12-11",
    bottom1_date: str = "2018-12-10",
    peak2_date: str = "2021-11-08",
    bottom2_date: str = "2022-11-21",
    peak3_date: str = "2025-10-06",
    projected_bear_days: int = 357,
    detailed_names: bool = False,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """BTC Macro Bull & Bear Cycles."""
    min_period = 2
    open_ = verify_series(open_, min_period)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if open_ is None or high is None or low is None or close is None:
        return None

    t_start = pd.Timestamp(start_date, tz="UTC")
    t_peak1 = pd.Timestamp(peak1_date, tz="UTC")
    t_bottom1 = pd.Timestamp(bottom1_date, tz="UTC")
    t_peak2 = pd.Timestamp(peak2_date, tz="UTC")
    t_bottom2 = pd.Timestamp(bottom2_date, tz="UTC")
    t_peak3 = pd.Timestamp(peak3_date, tz="UTC")
    t_bottom3 = t_peak3 + pd.to_timedelta(int(projected_bear_days), unit="D")

    ts = _resolve_time_index(close, time, start_date)

    n = len(close)
    state = np.full(n, np.nan, dtype=float)
    is_new_state = np.zeros(n, dtype=bool)
    cycle_start_price = np.full(n, np.nan, dtype=float)
    extremum_price = np.full(n, np.nan, dtype=float)
    pct_change = np.full(n, np.nan, dtype=float)
    days_elapsed = np.full(n, np.nan, dtype=float)

    last_extremum = np.nan
    running_extremum = np.nan
    running_start_price = np.nan
    running_start_time = pd.NaT

    open_values = open_.to_numpy()
    high_values = high.to_numpy()
    low_values = low.to_numpy()
    # Resolve time intervals once, preserving first-match priority.
    state[:] = np.select(
        [
            (ts >= t_start) & (ts < t_peak1),
            (ts >= t_peak1) & (ts < t_bottom1),
            (ts >= t_bottom1) & (ts < t_peak2),
            (ts >= t_peak2) & (ts < t_bottom2),
            (ts >= t_bottom2) & (ts < t_peak3),
            (ts >= t_peak3) & (ts < t_bottom3),
            ts >= t_bottom3,
        ],
        [1.0, -1.0, 1.0, -1.0, 1.0, -1.0, 1.0],
        default=np.nan,
    )
    day = pd.Timedelta(days=1)
    for i, (t, current_state) in enumerate(zip(ts, state)):
        prev_state = state[i - 1] if i > 0 else np.nan
        changed = (np.isnan(prev_state) and not np.isnan(current_state)) or (
            not np.isnan(prev_state) and not np.isnan(current_state) and current_state != prev_state
        )
        is_new_state[i] = changed

        if changed:
            running_start_price = open_values[i] if np.isnan(last_extremum) else last_extremum
            if current_state == 1.0:
                running_extremum = high_values[i]
            elif current_state == -1.0:
                running_extremum = low_values[i]
            else:
                running_extremum = np.nan
            running_start_time = t

        if np.isnan(current_state):
            continue

        if current_state == 1.0 and high_values[i] > running_extremum:
            running_extremum = high_values[i]
        elif current_state == -1.0 and low_values[i] < running_extremum:
            running_extremum = low_values[i]

        last_extremum = running_extremum
        cycle_start_price[i] = running_start_price
        extremum_price[i] = running_extremum

        if pd.notna(running_start_time) and running_start_price != 0:
            pct_change[i] = ((running_extremum - running_start_price) / running_start_price) * 100.0
            days_elapsed[i] = round((t - running_start_time) / day)

    suffix = f"{start_date}_{peak3_date}_{int(projected_bear_days)}".replace("-", "")
    name = (lambda base: f"{base}_{suffix}") if detailed_names else (lambda base: base)

    result = pd.DataFrame(
        {
            name("btc_cycle_state"): pd.Series(state, index=close.index, dtype=float),
            name("btc_cycle_is_new"): pd.Series(
                is_new_state.astype(int), index=close.index, dtype=int
            ),
            name("btc_cycle_start"): pd.Series(cycle_start_price, index=close.index, dtype=float),
            name("btc_cycle_extremum"): pd.Series(extremum_price, index=close.index, dtype=float),
            name("btc_cycle_pct"): pd.Series(pct_change, index=close.index, dtype=float),
            name("btc_cycle_days"): pd.Series(days_elapsed, index=close.index, dtype=float),
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    return finalize_dataframe(result, offset=offset, fillna=fillna)


btc_macro_bull_bear_cycles.__doc__ = """
Name:
    BTC Macro Bull & Bear Cycles

Description:
    Pine Script conversion of the BTC Macro Bull/Bear cycle regime model.
        The indicator classifies each bar into macro bull or bear phases using
        fixed transition dates, then tracks cycle metrics from each regime start.

        Key Features:
        - Date-based macro regime state (`1` bull, `-1` bear)
        - Transition marker on each bull/bear switch
        - Cycle anchor price (previous cycle extremum, or open on first cycle)
        - Running cycle extremum (high in bull, low in bear)
        - Running cycle percentage change and elapsed days

        Based on Pine script:
        "BTC Macro Bull & Bear Cycles"

Sources:
    Bamboo TA implementation in bamboo_ta.trend.btc_macro_bull_bear_cycles. See Description
    and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    t_start = pd.Timestamp(start_date, tz='UTC')
    t_peak1 = pd.Timestamp(peak1_date, tz='UTC')
    t_bottom1 = pd.Timestamp(bottom1_date, tz='UTC')
    t_peak2 = pd.Timestamp(peak2_date, tz='UTC')
    t_bottom2 = pd.Timestamp(bottom2_date, tz='UTC')
    t_peak3 = pd.Timestamp(peak3_date, tz='UTC')
    t_bottom3 = t_peak3 + pd.to_timedelta(int(projected_bear_days), unit='D')
    ts = _resolve_time_index(close, time, start_date)

Availability:
    Leading missing rows on the default reference input: 273
    (btc_cycle_state, btc_cycle_start, btc_cycle_extremum, btc_cycle_pct, btc_cycle_days); 0
    (btc_cycle_is_new).

Interpretation:
    Read btc_cycle_state alongside btc_cycle_is_new on the same row. The individual fields are
    described below.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - time (pandas.Series | None): Used in _resolve_time_index(close, time, start_date). Default is None.
    - start_date (str): Used in pd.Timestamp(start_date, tz='UTC'). Default is '2017-10-01'.
    - peak1_date (str): Used in pd.Timestamp(peak1_date, tz='UTC'). Default is '2017-12-11'.
    - bottom1_date (str): Used in pd.Timestamp(bottom1_date, tz='UTC'). Default is '2018-12-10'.
    - peak2_date (str): Used in pd.Timestamp(peak2_date, tz='UTC'). Default is '2021-11-08'.
    - bottom2_date (str): Used in pd.Timestamp(bottom2_date, tz='UTC'). Default is '2022-11-21'.
    - peak3_date (str): Used in pd.Timestamp(peak3_date, tz='UTC'). Default is '2025-10-06'.
    - projected_bear_days (int): Used in pd.to_timedelta(int(projected_bear_days), unit='D'). Default is 357.
    - detailed_names (bool): Enable the detailed names option when true. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``btc_cycle_state``, ``btc_cycle_is_new``, ``btc_cycle_start``, ``btc_cycle_extremum``, ``btc_cycle_pct``, ``btc_cycle_days``.

Column meaning + practical usage:
    btc_cycle_state:
        btc cycle state (BTC Macro Bull & Bear Cycles). Access this field with
        result['btc_cycle_state'].
    btc_cycle_is_new:
        btc cycle is new (BTC Macro Bull & Bear Cycles). Access this field with
        result['btc_cycle_is_new'].
    btc_cycle_start:
        btc cycle start (BTC Macro Bull & Bear Cycles). Access this field with
        result['btc_cycle_start'].
    btc_cycle_extremum:
        btc cycle extremum (BTC Macro Bull & Bear Cycles). Access this field with
        result['btc_cycle_extremum'].
    btc_cycle_pct:
        btc cycle pct (BTC Macro Bull & Bear Cycles). Access this field with
        result['btc_cycle_pct'].
    btc_cycle_days:
        btc cycle days (BTC Macro Bull & Bear Cycles). Access this field with
        result['btc_cycle_days'].

Examples:
    import bamboo_ta as bta
    import pandas as pd
    timestamps = pd.Series(df.index, index=df.index)
    columns = [
        'btc_cycle_state', 'btc_cycle_is_new', 'btc_cycle_start',
        'btc_cycle_extremum', 'btc_cycle_pct', 'btc_cycle_days',
    ]

    # Method 1: Direct multi-column assignment
    columns = ['btc_cycle_state', 'btc_cycle_is_new', 'btc_cycle_start', 'btc_cycle_extremum', 'btc_cycle_pct', 'btc_cycle_days']
    df[columns] = bta.btc_macro_bull_bear_cycles(
        df['open'], df['high'], df['low'], df['close'], time=timestamps
    )

    # Method 2: Named result and individual column access
    result = bta.btc_macro_bull_bear_cycles(
        df['open'], df['high'], df['low'], df['close'], time=timestamps
    )
    df['custom_btc_cycle_state'] = result['btc_cycle_state']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.btc_macro_bull_bear_cycles(
        df['open'], df['high'], df['low'], df['close'], time=timestamps
    ).add_prefix('btc_macro_bull_bear_cycles_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'btc_cycle_state']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.btc_macro_bull_bear_cycles(open_=df['open'], high=df['high'], low=df['low'], close=df['close'], time=timestamps)

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("btc_macro_bull_bear_cycles", alias="feature", open_=df['open'], high=df['high'], low=df['low'], close=df['close'], time=timestamps)
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["btc_macro_bull_bear_cycles"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
