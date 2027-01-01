"""Bamboo TA calculations for regression slope oscillator."""

# -*- coding: utf-8 -*-
# regression_slope_oscillator.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def _fmt(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def _log_regression_slope(src: pd.Series, length: int) -> pd.Series:
    if length <= 0:
        return pd.Series(np.nan, index=src.index, dtype=float)

    log_src = np.log(src)
    weights = np.arange(length, 0, -1, dtype=float)  # oldest..newest -> length..1
    sum_x = length * (length + 1) / 2.0
    sum_x2 = length * (length + 1) * (2 * length + 1) / 6.0
    den = (length * sum_x2) - (sum_x * sum_x)

    def _sum_xy(window: np.ndarray) -> float:
        return float(np.dot(window, weights))

    sum_y = log_src.rolling(window=length).sum()
    sum_xy = log_src.rolling(window=length).apply(_sum_xy, raw=True)
    slope = ((length * sum_xy) - (sum_x * sum_y)) / den
    return -slope  # Pine returns slope * -1


def regression_slope_oscillator(
    close: pd.Series,
    max_range: int = 100,
    min_range: int = 10,
    step: int = 5,
    signal_line: int = 7,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Regression Slope Oscillator [BigBeluga]."""
    max_range = max(int(max_range), 2)
    min_range = max(int(min_range), 2)
    if min_range > max_range:
        min_range, max_range = max_range, min_range
    step = max(int(step), 1)
    signal_line = max(int(signal_line), 1)
    offset = get_offset(offset)

    min_period = max_range + signal_line + 2
    close = verify_series(close, min_period)
    if close is None:
        return None

    lengths = list(range(min_range, max_range + 1, step))
    slope_columns = []
    for length in lengths:
        slope_columns.append(_log_regression_slope(close, length).rename(f"slope_{length}"))

    slopes_df = pd.concat(slope_columns, axis=1)
    # Pine array.avg on current bar slopes; require all slope samples present.
    slope_oscillator = slopes_df.mean(axis=1, skipna=False)
    sig_l = slope_oscillator.rolling(window=signal_line).mean()

    reversal_down = (
        (slope_oscillator < sig_l)
        & (slope_oscillator.shift(1) >= sig_l.shift(1))
        & (slope_oscillator > 0)
    ).astype(int)
    reversal_up = (
        (slope_oscillator > sig_l)
        & (slope_oscillator.shift(1) <= sig_l.shift(1))
        & (slope_oscillator < 0)
    ).astype(int)

    suffix = f"{min_range}_{max_range}_{step}_{signal_line}"
    result = pd.DataFrame(
        {
            f"rso_oscillator_{suffix}": slope_oscillator,
            f"rso_signal_{suffix}": sig_l,
            f"rso_reversal_up_{suffix}": reversal_up,
            f"rso_reversal_down_{suffix}": reversal_down,
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    return finalize_dataframe(result, offset=offset, fillna=fillna)


regression_slope_oscillator.__doc__ = """
Name:
    Regression Slope Oscillator [BigBeluga]

Description:
    Pine Script conversion of "Regression Slope Oscillator [BigBeluga]".
        The indicator computes multiple log-regression slopes across a configurable
        length range, averages them into a single oscillator, and applies a signal-line
        moving average for reversal detection.

        Key Features:
        - Multi-length log-regression slope sampling
        - Averaged oscillator across range [min_range .. max_range] with step spacing
        - Signal line smoothing for crossover-based reversals
        - Up/Down reversal flags with polarity filter around zero

        Based on TradingView script:
        "Regression Slope Oscillator [BigBeluga]"

Formula:
    - For each length in [min_range, max_range] by `step`:
        compute slope of linear regression on log(close), then multiply by -1
        - oscillator = average of all per-length slopes
        - signal = SMA(oscillator, signal_line)
        - reversal_down when oscillator crosses under signal and oscillator > 0
        - reversal_up when oscillator crosses over signal and oscillator < 0

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.regression_slope_oscillator. See
    Description and More info for background and references.

Availability:
    Leading missing rows on the default reference input: 99
    (rso_oscillator_10_100_5_7); 105 (rso_signal_10_100_5_7); 0 (rso_reversal_up_10_100_5_7,
    rso_reversal_down_10_100_5_7).

Interpretation:
    Read rso_oscillator_10_100_5_7 alongside rso_signal_10_100_5_7 on the same row. The
    individual fields are described below.

Parameters:
    - close (pandas.Series): Closing prices.
    - max_range (int): Used in max_range + 1. Default is 100.
    - min_range (int): Used in min_range > max_range. Default is 10.
    - step (int): Used in max(int(step), 1). Default is 5.
    - signal_line (int): Used in max_range + signal_line. Default is 7.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``rso_oscillator_10_100_5_7``, ``rso_signal_10_100_5_7``, ``rso_reversal_up_10_100_5_7``, ``rso_reversal_down_10_100_5_7``.

Column meaning + practical usage:
    rso_oscillator_10_100_5_7:
        rso oscillator (Regression Slope Oscillator [BigBeluga]). Access this field with
        result['rso_oscillator_10_100_5_7'].
    rso_signal_10_100_5_7:
        rso signal (Regression Slope Oscillator [BigBeluga]). Access this field with
        result['rso_signal_10_100_5_7'].
    rso_reversal_up_10_100_5_7:
        rso reversal up (Regression Slope Oscillator [BigBeluga]). Access this field with
        result['rso_reversal_up_10_100_5_7'].
    rso_reversal_down_10_100_5_7:
        rso reversal down (Regression Slope Oscillator [BigBeluga]). Access this field with
        result['rso_reversal_down_10_100_5_7'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['rso_oscillator_10_100_5_7', 'rso_signal_10_100_5_7', 'rso_reversal_up_10_100_5_7', 'rso_reversal_down_10_100_5_7']
    df[columns] = bta.regression_slope_oscillator(df['close'])

    # Method 2: Named result and individual column access
    result = bta.regression_slope_oscillator(df['close'])
    df['custom_rso_oscillator_10_100_5_7'] = result['rso_oscillator_10_100_5_7']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.regression_slope_oscillator(df['close']).add_prefix('regression_slope_oscillator_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.regression_slope_oscillator()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'rso_oscillator_10_100_5_7']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("regression_slope_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    - Pine logic from: interesting_pinescripts/regression_slope_oscillator.pine
        Remark:
        This script does not depend on external Pine libraries for its core math,
        so value parity is primarily driven by source data/timeframe alignment.
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["regression_slope_oscillator"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
