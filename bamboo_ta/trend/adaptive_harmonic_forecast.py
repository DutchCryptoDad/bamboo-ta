# -*- coding: utf-8 -*-
# adaptive_harmonic_forecast.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def _dominant_periods(window: np.ndarray, min_period: int, max_period: int, num_sines: int, basis=None) -> list[float]:
    """Periodogram-like dominant period detection on detrended window data."""
    length = len(window)
    if length < 5:
        return []

    t = np.arange(length, dtype=float)
    sum_x = t.sum()
    sum_y = window.sum()
    sum_xy = (t * window).sum()
    sum_x2 = (t * t).sum()

    denom = (length * sum_x2) - (sum_x * sum_x)
    if denom == 0.0:
        return []

    slope = ((length * sum_xy) - (sum_x * sum_y)) / denom
    intercept = (sum_y - slope * sum_x) / length
    detrended = window - (slope * t + intercept)

    periods = np.arange(min_period, max_period + 1, dtype=int)
    if len(periods) < 3:
        return []

    # Keep identical 1-D dot products, including close spectral peaks.
    powers = np.empty(len(periods))
    for i, period in enumerate(periods):
        if basis is None:
            angle = (2.0 * np.pi / float(period)) * t
            sin_term, cos_term = np.sin(angle), np.cos(angle)
        else:
            sin_term, cos_term = basis[0][i], basis[1][i]
        sum_s = np.dot(detrended, sin_term)
        sum_c = np.dot(detrended, cos_term)
        powers[i] = sum_s * sum_s + sum_c * sum_c

    peak_indices: list[int] = []
    for i in range(1, len(powers) - 1):
        if powers[i] > powers[i - 1] and powers[i] > powers[i + 1]:
            peak_indices.append(i)

    if not peak_indices:
        return []

    peak_powers = powers[peak_indices]
    peak_periods = periods[peak_indices].astype(float)

    order = np.argsort(peak_powers)[::-1]
    keep = order[: min(num_sines, len(order))]
    return peak_periods[keep].tolist()


def _composite_beta(window: np.ndarray, periods: list[float]) -> np.ndarray | None:
    """Solve Beta = inv(X'X) X'Y as in Pine script. Return None if singular."""
    length = len(window)
    num_waves = len(periods)
    num_cols = (num_waves * 2) + 2

    x = np.zeros((length, num_cols), dtype=float)
    y = window.reshape(-1, 1)
    t = np.arange(length, dtype=float)

    for j, period in enumerate(periods):
        w = 2.0 * np.pi / period
        x[:, j * 2] = np.sin(w * t)
        x[:, j * 2 + 1] = np.cos(w * t)

    x[:, num_cols - 2] = t
    x[:, num_cols - 1] = 1.0

    xtx = x.T @ x
    try:
        xtx_inv = np.linalg.inv(xtx)
    except np.linalg.LinAlgError:
        return None

    return xtx_inv @ (x.T @ y)


def _y_hat(t_rel: float, beta: np.ndarray, periods: list[float]) -> float:
    """Evaluate harmonic + linear model at relative time index."""
    y = 0.0
    for j, period in enumerate(periods):
        w = 2.0 * np.pi / period
        a = beta[j * 2, 0]
        b = beta[j * 2 + 1, 0]
        y += a * np.sin(w * t_rel) + b * np.cos(w * t_rel)

    y += beta[-2, 0] * t_rel
    y += beta[-1, 0]
    return y


def _build_future_index(index: pd.Index, steps: int) -> pd.Index:
    """Create a best-effort forward index for forecast rows."""
    if isinstance(index, pd.DatetimeIndex) and len(index) > 0:
        freq = index.freq or pd.DatetimeIndex(index, freq="infer").freq
        if freq is not None:
            offset = pd.tseries.frequencies.to_offset(freq)
            start = index[-1] + offset
            return pd.date_range(start=start, periods=steps, freq=freq)

    if isinstance(index, pd.RangeIndex):
        step = index.step or 1
        start = index.stop
        stop = start + step * steps
        return pd.RangeIndex(start=start, stop=stop, step=step)

    return pd.RangeIndex(start=len(index), stop=len(index) + steps, step=1)


def _fit_window(window, min_period, num_sines, extrapolation_bars, *, endpoint=False, basis=None):
    fit_lookback = max_period = len(window)
    fit_vals = trend_vals = None
    slope = np.nan
    periods = _dominant_periods(window, min_period, max_period, num_sines, basis)
    beta = _composite_beta(window, periods) if periods else None

    forecast_values = [np.nan] * extrapolation_bars
    forecast_dirs = [np.nan] * extrapolation_bars
    reversal_marks = [0] * extrapolation_bars
    period_values = [np.nan] * num_sines

    if beta is not None:
        slope = float(beta[-2, 0])
        intercept = float(beta[-1, 0])


        start = fit_lookback - 1 if endpoint else 0
        fit_vals = np.array([_y_hat(float(i), beta, periods) for i in range(start, fit_lookback)])
        trend_vals = np.array([slope * i + intercept for i in range(start, fit_lookback)])

        for i in range(extrapolation_bars):
            t_rel = float((fit_lookback - 1) + (i + 1))
            forecast_values[i] = _y_hat(t_rel, beta, periods)

        for i in range(extrapolation_bars):
            prev_val = fit_vals[-1] if i == 0 else forecast_values[i - 1]
            curr_val = forecast_values[i]
            if not np.isnan(curr_val) and not np.isnan(prev_val):
                forecast_dirs[i] = 1.0 if curr_val >= prev_val else -1.0

        for i in range(1, extrapolation_bars - 1):
            prev_val = forecast_values[i - 1]
            curr_val = forecast_values[i]
            next_val = forecast_values[i + 1]
            if np.isnan(prev_val) or np.isnan(curr_val) or np.isnan(next_val):
                continue
            if curr_val > prev_val and curr_val > next_val:
                reversal_marks[i] = -1
            elif curr_val < prev_val and curr_val < next_val:
                reversal_marks[i] = 1

        for i, period in enumerate(periods[:num_sines]):
            period_values[i] = period

    return fit_vals, trend_vals, slope, forecast_values, forecast_dirs, reversal_marks, period_values


def _causal(close, fit_lookback, extrapolation_bars, num_sines, min_period, return_forecast):
    """Date every model and its horizon estimates at the last observed bar."""
    size = max(int(fit_lookback), 5)
    horizon = max(int(extrapolation_bars), 1)
    count = min(max(int(num_sines), 1), 10)
    minimum = max(int(min_period), 5)
    close = verify_series(close, size)
    if close is None:
        return None
    suffix = f"{size}_{horizon}_{count}_{minimum}"
    fields = ["FIT", "TREND", "SLOPE"]
    for field in ("FWD", "FWD_DIR", "REV", "PERIOD"):
        width = count if field == "PERIOD" else horizon
        fields.extend(f"{field}_{step}" for step in range(1, width + 1))
    output = np.full((len(close), len(fields)), np.nan)
    prices = close.to_numpy(dtype=float)
    # Reuse only price-independent terms. Bound each table to 4 MiB.
    basis = None
    if 3 <= size - minimum + 1 and size * (size - minimum + 1) <= 524288:
        omega = 2.0 * np.pi / np.arange(minimum, size + 1, dtype=float)
        angles = omega[:, None] * np.arange(size, dtype=float)
        basis = np.sin(angles), np.cos(angles)
        del angles
    for end in range(size, len(close) + 1):
        fit, trend, slope, forecasts, directions, reversals, periods = _fit_window(
            prices[end - size:end], minimum, count, horizon, endpoint=True, basis=basis
        )
        if fit is not None:
            output[end - 1, :3] = fit[-1], trend[-1], slope
        output[end - 1, 3:] = [*forecasts, *directions, *reversals, *periods]
    columns = [f"AHF_{field}_{suffix}" for field in fields]
    return pd.DataFrame(output, index=close.index, columns=columns)


def adaptive_harmonic_forecast(
    close: pd.Series,
    fit_lookback: int = 100,
    extrapolation_bars: int = 50,
    num_sines: int = 5,
    min_period: int = 10,
    return_forecast: bool = False,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | tuple[pd.DataFrame, pd.DataFrame]:
    """Adaptive Harmonic Forecast."""
    fit_lookback = max(int(fit_lookback), 5)
    extrapolation_bars = max(int(extrapolation_bars), 1)
    num_sines = min(max(int(num_sines), 1), 10)
    min_period = max(int(min_period), 5)

    close = verify_series(close, fit_lookback)
    offset = get_offset(offset)

    if close is None:
        return None

    window = close.iloc[-fit_lookback:].to_numpy(dtype=float)

    fit_series = pd.Series(np.nan, index=close.index, dtype=float)
    trend_series = pd.Series(np.nan, index=close.index, dtype=float)
    slope_series = pd.Series(np.nan, index=close.index, dtype=float)

    fit, trend, slope, forecast_values, forecast_dirs, reversal_marks, period_values = _fit_window(
        window, min_period, num_sines, extrapolation_bars
    )
    if fit is not None:
        fit_series.iloc[-fit_lookback:] = fit
        trend_series.iloc[-fit_lookback:] = trend
        slope_series.iloc[-1] = slope

    columns: dict[str, pd.Series] = {
        f"AHF_FIT_{fit_lookback}_{extrapolation_bars}_{num_sines}_{min_period}": fit_series,
        f"AHF_TREND_{fit_lookback}_{extrapolation_bars}_{num_sines}_{min_period}": trend_series,
        f"AHF_SLOPE_{fit_lookback}_{extrapolation_bars}_{num_sines}_{min_period}": slope_series,
    }

    for i in range(extrapolation_bars):
        col_name = f"AHF_FWD_{i + 1}_{fit_lookback}_{extrapolation_bars}_{num_sines}_{min_period}"
        series = pd.Series(np.nan, index=close.index, dtype=float)
        series.iloc[-1] = forecast_values[i]
        columns[col_name] = series

    for i in range(extrapolation_bars):
        col_name = f"AHF_FWD_DIR_{i + 1}_{fit_lookback}_{extrapolation_bars}_{num_sines}_{min_period}"
        series = pd.Series(np.nan, index=close.index, dtype=float)
        series.iloc[-1] = forecast_dirs[i]
        columns[col_name] = series

    for i in range(extrapolation_bars):
        col_name = f"AHF_REV_{i + 1}_{fit_lookback}_{extrapolation_bars}_{num_sines}_{min_period}"
        series = pd.Series(np.nan, index=close.index, dtype=float)
        series.iloc[-1] = reversal_marks[i]
        columns[col_name] = series

    for i in range(num_sines):
        col_name = f"AHF_PERIOD_{i + 1}_{fit_lookback}_{extrapolation_bars}_{num_sines}_{min_period}"
        series = pd.Series(np.nan, index=close.index, dtype=float)
        series.iloc[-1] = period_values[i]
        columns[col_name] = series

    result = pd.DataFrame(columns, index=close.index)

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    result = finalize_dataframe(result, offset=offset, fillna=fillna)

    if not return_forecast:
        return result

    suffix = f"{fit_lookback}_{extrapolation_bars}_{num_sines}_{min_period}"
    future_index = _build_future_index(close.index, extrapolation_bars)

    forecast_frame = pd.DataFrame(
        {
            f"AHF_FORECAST_{suffix}": pd.Series(forecast_values, index=future_index, dtype=float),
            f"AHF_FWD_DIR_{suffix}": pd.Series(forecast_dirs, index=future_index, dtype=float),
            f"AHF_REV_{suffix}": pd.Series(reversal_marks, index=future_index, dtype=float),
            f"AHF_STEP_{suffix}": pd.Series(np.arange(1, extrapolation_bars + 1), index=future_index, dtype=float),
        }
    )

    for i in range(num_sines):
        forecast_frame[f"AHF_PERIOD_{i + 1}_{suffix}"] = period_values[i]

    if prefix:
        forecast_frame = forecast_frame.add_prefix(f"{prefix}_")

    forecast_frame = finalize_dataframe(forecast_frame, offset=offset, fillna=fillna)
    return result, forecast_frame


adaptive_harmonic_forecast.__doc__ = """
Name:
    Adaptive Harmonic Forecast

Description:
    Converts LuxAlgo's Adaptive Harmonic Forecast Pine script into a Bamboo-TA
        DataFrame indicator. The model detects dominant cycle periods from detrended
        closing prices, fits a composite harmonic regression (sin/cos waves + linear trend),
        and outputs both in-sample fit and forward forecast states.

        Key Features:
        - Automatic dominant cycle detection using periodogram-like power peaks
        - Composite harmonic regression with configurable number of sinusoid terms
        - In-sample fitted line and linear trend component over the fit window
        - Forward forecast values, direction states, and projected reversal markers
        - Last-bar outputs for detected cycle periods (table-equivalent data)

        Based on LuxAlgo's TradingView script:
        "Adaptive Harmonic Forecast [LuxAlgo]"

Formula:
    1. Detrend the last `fit_lookback` closes using linear regression.
        2. Compute periodogram power for periods in [`min_period`, `fit_lookback`].
        3. Keep local maxima and select strongest `num_sines` periods.
        4. Solve OLS with basis [sin(wt), cos(wt)] for selected periods + [t, 1].
        5. Produce in-sample fit, trend line, and `extrapolation_bars` forward values.

    FIT and TREND reconstruct the last fit window using all its observations.
    SLOPE, PERIOD, FWD, FWD_DIR and REV describe the final bar's model only.
    For a historical decision, refit on the prefix ending at that bar and
    read its last row without filling. The separate forecast frame contains
    model projections beyond that cutoff, including predicted reversals.

Parameters:
    - close (pandas.Series): Closing prices.
    - fit_lookback (int): Controls the fit lookback calculation. Default is 100.
    - extrapolation_bars (int): Controls the extrapolation bars calculation. Default is 50.
    - num_sines (int): Controls the num sines calculation. Default is 5.
    - min_period (int): Controls the min period calculation. Default is 10.
    - return_forecast (bool): Controls the return forecast calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``AHF_FIT_100_50_5_10``, ``AHF_TREND_100_50_5_10``, ``AHF_SLOPE_100_50_5_10``, ``AHF_FWD_1_100_50_5_10``, ``AHF_FWD_2_100_50_5_10``, ``AHF_FWD_3_100_50_5_10``, ``AHF_FWD_4_100_50_5_10``, ``AHF_FWD_5_100_50_5_10``, ``AHF_FWD_6_100_50_5_10``, ``AHF_FWD_7_100_50_5_10``, ``AHF_FWD_8_100_50_5_10``, ``AHF_FWD_9_100_50_5_10``, ``AHF_FWD_10_100_50_5_10``, ``AHF_FWD_11_100_50_5_10``, ``AHF_FWD_12_100_50_5_10``, ``AHF_FWD_13_100_50_5_10``, ``AHF_FWD_14_100_50_5_10``, ``AHF_FWD_15_100_50_5_10``, ``AHF_FWD_16_100_50_5_10``, ``AHF_FWD_17_100_50_5_10``, ``AHF_FWD_18_100_50_5_10``, ``AHF_FWD_19_100_50_5_10``, ``AHF_FWD_20_100_50_5_10``, ``AHF_FWD_21_100_50_5_10``, ``AHF_FWD_22_100_50_5_10``, ``AHF_FWD_23_100_50_5_10``, ``AHF_FWD_24_100_50_5_10``, ``AHF_FWD_25_100_50_5_10``, ``AHF_FWD_26_100_50_5_10``, ``AHF_FWD_27_100_50_5_10``, ``AHF_FWD_28_100_50_5_10``, ``AHF_FWD_29_100_50_5_10``, ``AHF_FWD_30_100_50_5_10``, ``AHF_FWD_31_100_50_5_10``, ``AHF_FWD_32_100_50_5_10``, ``AHF_FWD_33_100_50_5_10``, ``AHF_FWD_34_100_50_5_10``, ``AHF_FWD_35_100_50_5_10``, ``AHF_FWD_36_100_50_5_10``, ``AHF_FWD_37_100_50_5_10``, ``AHF_FWD_38_100_50_5_10``, ``AHF_FWD_39_100_50_5_10``, ``AHF_FWD_40_100_50_5_10``, ``AHF_FWD_41_100_50_5_10``, ``AHF_FWD_42_100_50_5_10``, ``AHF_FWD_43_100_50_5_10``, ``AHF_FWD_44_100_50_5_10``, ``AHF_FWD_45_100_50_5_10``, ``AHF_FWD_46_100_50_5_10``, ``AHF_FWD_47_100_50_5_10``, ``AHF_FWD_48_100_50_5_10``, ``AHF_FWD_49_100_50_5_10``, ``AHF_FWD_50_100_50_5_10``, ``AHF_FWD_DIR_1_100_50_5_10``, ``AHF_FWD_DIR_2_100_50_5_10``, ``AHF_FWD_DIR_3_100_50_5_10``, ``AHF_FWD_DIR_4_100_50_5_10``, ``AHF_FWD_DIR_5_100_50_5_10``, ``AHF_FWD_DIR_6_100_50_5_10``, ``AHF_FWD_DIR_7_100_50_5_10``, ``AHF_FWD_DIR_8_100_50_5_10``, ``AHF_FWD_DIR_9_100_50_5_10``, ``AHF_FWD_DIR_10_100_50_5_10``, ``AHF_FWD_DIR_11_100_50_5_10``, ``AHF_FWD_DIR_12_100_50_5_10``, ``AHF_FWD_DIR_13_100_50_5_10``, ``AHF_FWD_DIR_14_100_50_5_10``, ``AHF_FWD_DIR_15_100_50_5_10``, ``AHF_FWD_DIR_16_100_50_5_10``, ``AHF_FWD_DIR_17_100_50_5_10``, ``AHF_FWD_DIR_18_100_50_5_10``, ``AHF_FWD_DIR_19_100_50_5_10``, ``AHF_FWD_DIR_20_100_50_5_10``, ``AHF_FWD_DIR_21_100_50_5_10``, ``AHF_FWD_DIR_22_100_50_5_10``, ``AHF_FWD_DIR_23_100_50_5_10``, ``AHF_FWD_DIR_24_100_50_5_10``, ``AHF_FWD_DIR_25_100_50_5_10``, ``AHF_FWD_DIR_26_100_50_5_10``, ``AHF_FWD_DIR_27_100_50_5_10``, ``AHF_FWD_DIR_28_100_50_5_10``, ``AHF_FWD_DIR_29_100_50_5_10``, ``AHF_FWD_DIR_30_100_50_5_10``, ``AHF_FWD_DIR_31_100_50_5_10``, ``AHF_FWD_DIR_32_100_50_5_10``, ``AHF_FWD_DIR_33_100_50_5_10``, ``AHF_FWD_DIR_34_100_50_5_10``, ``AHF_FWD_DIR_35_100_50_5_10``, ``AHF_FWD_DIR_36_100_50_5_10``, ``AHF_FWD_DIR_37_100_50_5_10``, ``AHF_FWD_DIR_38_100_50_5_10``, ``AHF_FWD_DIR_39_100_50_5_10``, ``AHF_FWD_DIR_40_100_50_5_10``, ``AHF_FWD_DIR_41_100_50_5_10``, ``AHF_FWD_DIR_42_100_50_5_10``, ``AHF_FWD_DIR_43_100_50_5_10``, ``AHF_FWD_DIR_44_100_50_5_10``, ``AHF_FWD_DIR_45_100_50_5_10``, ``AHF_FWD_DIR_46_100_50_5_10``, ``AHF_FWD_DIR_47_100_50_5_10``, ``AHF_FWD_DIR_48_100_50_5_10``, ``AHF_FWD_DIR_49_100_50_5_10``, ``AHF_FWD_DIR_50_100_50_5_10``, ``AHF_REV_1_100_50_5_10``, ``AHF_REV_2_100_50_5_10``, ``AHF_REV_3_100_50_5_10``, ``AHF_REV_4_100_50_5_10``, ``AHF_REV_5_100_50_5_10``, ``AHF_REV_6_100_50_5_10``, ``AHF_REV_7_100_50_5_10``, ``AHF_REV_8_100_50_5_10``, ``AHF_REV_9_100_50_5_10``, ``AHF_REV_10_100_50_5_10``, ``AHF_REV_11_100_50_5_10``, ``AHF_REV_12_100_50_5_10``, ``AHF_REV_13_100_50_5_10``, ``AHF_REV_14_100_50_5_10``, ``AHF_REV_15_100_50_5_10``, ``AHF_REV_16_100_50_5_10``, ``AHF_REV_17_100_50_5_10``, ``AHF_REV_18_100_50_5_10``, ``AHF_REV_19_100_50_5_10``, ``AHF_REV_20_100_50_5_10``, ``AHF_REV_21_100_50_5_10``, ``AHF_REV_22_100_50_5_10``, ``AHF_REV_23_100_50_5_10``, ``AHF_REV_24_100_50_5_10``, ``AHF_REV_25_100_50_5_10``, ``AHF_REV_26_100_50_5_10``, ``AHF_REV_27_100_50_5_10``, ``AHF_REV_28_100_50_5_10``, ``AHF_REV_29_100_50_5_10``, ``AHF_REV_30_100_50_5_10``, ``AHF_REV_31_100_50_5_10``, ``AHF_REV_32_100_50_5_10``, ``AHF_REV_33_100_50_5_10``, ``AHF_REV_34_100_50_5_10``, ``AHF_REV_35_100_50_5_10``, ``AHF_REV_36_100_50_5_10``, ``AHF_REV_37_100_50_5_10``, ``AHF_REV_38_100_50_5_10``, ``AHF_REV_39_100_50_5_10``, ``AHF_REV_40_100_50_5_10``, ``AHF_REV_41_100_50_5_10``, ``AHF_REV_42_100_50_5_10``, ``AHF_REV_43_100_50_5_10``, ``AHF_REV_44_100_50_5_10``, ``AHF_REV_45_100_50_5_10``, ``AHF_REV_46_100_50_5_10``, ``AHF_REV_47_100_50_5_10``, ``AHF_REV_48_100_50_5_10``, ``AHF_REV_49_100_50_5_10``, ``AHF_REV_50_100_50_5_10``, ``AHF_PERIOD_1_100_50_5_10``, ``AHF_PERIOD_2_100_50_5_10``, ``AHF_PERIOD_3_100_50_5_10``, ``AHF_PERIOD_4_100_50_5_10``, ``AHF_PERIOD_5_100_50_5_10``.

Column meaning + practical usage:
    AHF_FIT_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_TREND_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_SLOPE_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_1_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_2_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_3_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_4_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_5_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_6_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_7_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_8_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_9_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_10_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_11_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_12_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_13_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_14_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_15_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_16_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_17_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_18_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_19_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_20_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_21_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_22_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_23_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_24_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_25_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_26_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_27_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_28_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_29_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_30_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_31_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_32_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_33_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_34_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_35_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_36_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_37_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_38_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_39_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_40_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_41_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_42_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_43_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_44_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_45_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_46_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_47_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_48_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_49_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_50_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_1_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_2_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_3_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_4_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_5_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_6_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_7_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_8_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_9_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_10_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_11_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_12_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_13_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_14_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_15_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_16_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_17_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_18_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_19_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_20_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_21_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_22_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_23_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_24_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_25_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_26_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_27_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_28_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_29_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_30_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_31_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_32_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_33_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_34_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_35_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_36_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_37_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_38_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_39_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_40_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_41_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_42_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_43_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_44_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_45_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_46_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_47_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_48_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_49_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_FWD_DIR_50_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_1_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_2_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_3_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_4_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_5_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_6_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_7_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_8_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_9_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_10_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_11_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_12_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_13_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_14_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_15_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_16_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_17_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_18_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_19_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_20_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_21_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_22_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_23_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_24_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_25_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_26_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_27_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_28_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_29_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_30_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_31_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_32_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_33_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_34_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_35_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_36_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_37_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_38_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_39_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_40_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_41_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_42_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_43_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_44_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_45_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_46_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_47_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_48_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_49_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_REV_50_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_PERIOD_1_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_PERIOD_2_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_PERIOD_3_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_PERIOD_4_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.
    AHF_PERIOD_5_100_50_5_10:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['AHF_FIT_100_50_5_10', 'AHF_TREND_100_50_5_10', 'AHF_SLOPE_100_50_5_10', 'AHF_FWD_1_100_50_5_10', 'AHF_FWD_2_100_50_5_10', 'AHF_FWD_3_100_50_5_10', 'AHF_FWD_4_100_50_5_10', 'AHF_FWD_5_100_50_5_10', 'AHF_FWD_6_100_50_5_10', 'AHF_FWD_7_100_50_5_10', 'AHF_FWD_8_100_50_5_10', 'AHF_FWD_9_100_50_5_10', 'AHF_FWD_10_100_50_5_10', 'AHF_FWD_11_100_50_5_10', 'AHF_FWD_12_100_50_5_10', 'AHF_FWD_13_100_50_5_10', 'AHF_FWD_14_100_50_5_10', 'AHF_FWD_15_100_50_5_10', 'AHF_FWD_16_100_50_5_10', 'AHF_FWD_17_100_50_5_10', 'AHF_FWD_18_100_50_5_10', 'AHF_FWD_19_100_50_5_10', 'AHF_FWD_20_100_50_5_10', 'AHF_FWD_21_100_50_5_10', 'AHF_FWD_22_100_50_5_10', 'AHF_FWD_23_100_50_5_10', 'AHF_FWD_24_100_50_5_10', 'AHF_FWD_25_100_50_5_10', 'AHF_FWD_26_100_50_5_10', 'AHF_FWD_27_100_50_5_10', 'AHF_FWD_28_100_50_5_10', 'AHF_FWD_29_100_50_5_10', 'AHF_FWD_30_100_50_5_10', 'AHF_FWD_31_100_50_5_10', 'AHF_FWD_32_100_50_5_10', 'AHF_FWD_33_100_50_5_10', 'AHF_FWD_34_100_50_5_10', 'AHF_FWD_35_100_50_5_10', 'AHF_FWD_36_100_50_5_10', 'AHF_FWD_37_100_50_5_10', 'AHF_FWD_38_100_50_5_10', 'AHF_FWD_39_100_50_5_10', 'AHF_FWD_40_100_50_5_10', 'AHF_FWD_41_100_50_5_10', 'AHF_FWD_42_100_50_5_10', 'AHF_FWD_43_100_50_5_10', 'AHF_FWD_44_100_50_5_10', 'AHF_FWD_45_100_50_5_10', 'AHF_FWD_46_100_50_5_10', 'AHF_FWD_47_100_50_5_10', 'AHF_FWD_48_100_50_5_10', 'AHF_FWD_49_100_50_5_10', 'AHF_FWD_50_100_50_5_10', 'AHF_FWD_DIR_1_100_50_5_10', 'AHF_FWD_DIR_2_100_50_5_10', 'AHF_FWD_DIR_3_100_50_5_10', 'AHF_FWD_DIR_4_100_50_5_10', 'AHF_FWD_DIR_5_100_50_5_10', 'AHF_FWD_DIR_6_100_50_5_10', 'AHF_FWD_DIR_7_100_50_5_10', 'AHF_FWD_DIR_8_100_50_5_10', 'AHF_FWD_DIR_9_100_50_5_10', 'AHF_FWD_DIR_10_100_50_5_10', 'AHF_FWD_DIR_11_100_50_5_10', 'AHF_FWD_DIR_12_100_50_5_10', 'AHF_FWD_DIR_13_100_50_5_10', 'AHF_FWD_DIR_14_100_50_5_10', 'AHF_FWD_DIR_15_100_50_5_10', 'AHF_FWD_DIR_16_100_50_5_10', 'AHF_FWD_DIR_17_100_50_5_10', 'AHF_FWD_DIR_18_100_50_5_10', 'AHF_FWD_DIR_19_100_50_5_10', 'AHF_FWD_DIR_20_100_50_5_10', 'AHF_FWD_DIR_21_100_50_5_10', 'AHF_FWD_DIR_22_100_50_5_10', 'AHF_FWD_DIR_23_100_50_5_10', 'AHF_FWD_DIR_24_100_50_5_10', 'AHF_FWD_DIR_25_100_50_5_10', 'AHF_FWD_DIR_26_100_50_5_10', 'AHF_FWD_DIR_27_100_50_5_10', 'AHF_FWD_DIR_28_100_50_5_10', 'AHF_FWD_DIR_29_100_50_5_10', 'AHF_FWD_DIR_30_100_50_5_10', 'AHF_FWD_DIR_31_100_50_5_10', 'AHF_FWD_DIR_32_100_50_5_10', 'AHF_FWD_DIR_33_100_50_5_10', 'AHF_FWD_DIR_34_100_50_5_10', 'AHF_FWD_DIR_35_100_50_5_10', 'AHF_FWD_DIR_36_100_50_5_10', 'AHF_FWD_DIR_37_100_50_5_10', 'AHF_FWD_DIR_38_100_50_5_10', 'AHF_FWD_DIR_39_100_50_5_10', 'AHF_FWD_DIR_40_100_50_5_10', 'AHF_FWD_DIR_41_100_50_5_10', 'AHF_FWD_DIR_42_100_50_5_10', 'AHF_FWD_DIR_43_100_50_5_10', 'AHF_FWD_DIR_44_100_50_5_10', 'AHF_FWD_DIR_45_100_50_5_10', 'AHF_FWD_DIR_46_100_50_5_10', 'AHF_FWD_DIR_47_100_50_5_10', 'AHF_FWD_DIR_48_100_50_5_10', 'AHF_FWD_DIR_49_100_50_5_10', 'AHF_FWD_DIR_50_100_50_5_10', 'AHF_REV_1_100_50_5_10', 'AHF_REV_2_100_50_5_10', 'AHF_REV_3_100_50_5_10', 'AHF_REV_4_100_50_5_10', 'AHF_REV_5_100_50_5_10', 'AHF_REV_6_100_50_5_10', 'AHF_REV_7_100_50_5_10', 'AHF_REV_8_100_50_5_10', 'AHF_REV_9_100_50_5_10', 'AHF_REV_10_100_50_5_10', 'AHF_REV_11_100_50_5_10', 'AHF_REV_12_100_50_5_10', 'AHF_REV_13_100_50_5_10', 'AHF_REV_14_100_50_5_10', 'AHF_REV_15_100_50_5_10', 'AHF_REV_16_100_50_5_10', 'AHF_REV_17_100_50_5_10', 'AHF_REV_18_100_50_5_10', 'AHF_REV_19_100_50_5_10', 'AHF_REV_20_100_50_5_10', 'AHF_REV_21_100_50_5_10', 'AHF_REV_22_100_50_5_10', 'AHF_REV_23_100_50_5_10', 'AHF_REV_24_100_50_5_10', 'AHF_REV_25_100_50_5_10', 'AHF_REV_26_100_50_5_10', 'AHF_REV_27_100_50_5_10', 'AHF_REV_28_100_50_5_10', 'AHF_REV_29_100_50_5_10', 'AHF_REV_30_100_50_5_10', 'AHF_REV_31_100_50_5_10', 'AHF_REV_32_100_50_5_10', 'AHF_REV_33_100_50_5_10', 'AHF_REV_34_100_50_5_10', 'AHF_REV_35_100_50_5_10', 'AHF_REV_36_100_50_5_10', 'AHF_REV_37_100_50_5_10', 'AHF_REV_38_100_50_5_10', 'AHF_REV_39_100_50_5_10', 'AHF_REV_40_100_50_5_10', 'AHF_REV_41_100_50_5_10', 'AHF_REV_42_100_50_5_10', 'AHF_REV_43_100_50_5_10', 'AHF_REV_44_100_50_5_10', 'AHF_REV_45_100_50_5_10', 'AHF_REV_46_100_50_5_10', 'AHF_REV_47_100_50_5_10', 'AHF_REV_48_100_50_5_10', 'AHF_REV_49_100_50_5_10', 'AHF_REV_50_100_50_5_10', 'AHF_PERIOD_1_100_50_5_10', 'AHF_PERIOD_2_100_50_5_10', 'AHF_PERIOD_3_100_50_5_10', 'AHF_PERIOD_4_100_50_5_10', 'AHF_PERIOD_5_100_50_5_10']
    df[columns] = bta.adaptive_harmonic_forecast(df['close'])

    # Method 2: Named result and individual column access
    result = bta.adaptive_harmonic_forecast(df['close'])
    df['custom_AHF_FIT_100_50_5_10'] = result['AHF_FIT_100_50_5_10']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.adaptive_harmonic_forecast(df['close']).add_prefix('adaptive_harmonic_forecast_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.adaptive_harmonic_forecast()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'AHF_FIT_100_50_5_10']].dropna()

More info:
    https://www.tradingview.com/pine-script-reference/v6/
"""

def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['adaptive_harmonic_forecast'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
