"""Bamboo TA calculations for jurik moving average."""

# -*- coding: utf-8 -*-
# jurik_moving_average.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)


def jurik_moving_average(
    close: pd.Series,
    length: int = 7,
    phase: float = 0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Jurik Moving Average (JMA)."""
    _length = int(length) if length > 0 else 7
    close = verify_series(close, _length)
    offset = get_offset(offset)

    if close is None:
        return None

    phase = float(phase)
    jma_values = np.zeros(len(close))
    volty = np.zeros(len(close))
    v_sum = np.zeros(len(close))

    last_a = last_v = 0.0
    last_f = close.iloc[0]
    jma_values[0] = ma1 = u_band = l_band = last_f
    det0 = det1 = ma2 = 0.0

    sum_length = 10
    length_adj = 0.5 * (_length - 1)
    pr = 0.5 if phase < -100 else 2.5 if phase > 100 else 1.5 + phase * 0.01
    length1 = max((np.log(np.sqrt(length_adj)) / np.log(2.0)) + 2.0, 0)
    pow1 = max(length1 - 2.0, 0.5)
    length2 = length1 * np.sqrt(length_adj)
    bet = length2 / (length2 + 1)
    beta = 0.45 * (_length - 1) / (0.45 * (_length - 1) + 2.0)

    close_values = close.to_numpy()
    for i in range(1, len(close)):
        price = close_values[i]
        del1 = price - u_band
        del2 = price - l_band
        volty[i] = max(abs(del1), abs(del2)) if abs(del1) != abs(del2) else 0.0

        v_sum[i] = v_sum[i - 1] + (volty[i] - volty[max(i - sum_length, 0)]) / sum_length
        avg_volty = np.mean(v_sum[max(i - 65, 0) : i + 1])
        d_volty = 0 if avg_volty == 0 else volty[i] / avg_volty
        r_volty = max(1.0, min(np.power(length1, 1 / pow1), d_volty))

        pow2 = np.power(r_volty, pow1)
        kv = np.power(bet, np.sqrt(pow2))
        u_band = price if del1 > 0 else price - (kv * del1)
        l_band = price if del2 < 0 else price - (kv * del2)

        power = np.power(r_volty, pow1)
        alpha = np.power(beta, power)

        ma1 = ((1 - alpha) * price) + (alpha * ma1)

        det0 = ((price - ma1) * (1 - beta)) + (beta * det0)
        ma2 = ma1 + pr * det0

        det1 = ((ma2 - jma_values[i - 1]) * (1 - alpha) * (1 - alpha)) + (alpha * alpha * det1)
        jma_values[i] = jma_values[i - 1] + det1

    jma_values[: _length - 1] = np.nan
    jma_series = pd.Series(jma_values, index=close.index)

    name = "jma"
    if prefix:
        name = f"{prefix}_{name}"
    jma_series.name = name

    fill_value = resolve_fillna(fillna)
    jma_series = apply_offset_and_fill(jma_series, offset=offset, fillna=fill_value)
    return jma_series


jurik_moving_average.__doc__ = """
Name:
    Jurik Moving Average (JMA)

Description:
    Mark Jurik's Moving Average (JMA) is an adaptive moving average that combines volatility
        bands, adaptive EMA smoothing, and a Kalman filter stage to produce a smooth yet responsive line.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.jurik_moving_average. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    _length = int(length) if length > 0 else 7
    phase = float(phase)
    length_adj = 0.5 * (_length - 1)
    pr = 0.5 if phase < -100 else 2.5 if phase > 100 else 1.5 + phase * 0.01
    length1 = max(np.log(np.sqrt(length_adj)) / np.log(2.0) + 2.0, 0)
    pow1 = max(length1 - 2.0, 0.5)
    length2 = length1 * np.sqrt(length_adj)
    bet = length2 / (length2 + 1)

Availability:
    Default reference input, before filling or shifting: 6 leading missing rows.

Interpretation:
    Track changes in jma between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 7.
    - phase (float): Used in phase > 100. Default is 0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``jma``.

Column meaning + practical usage:
    jma:
        Track changes in jma between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['jma'] = bta.jurik_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.jurik_moving_average(df['close'])
    df['custom_jurik_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.jurik_moving_average(df['close']).rename('jurik_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.jurik_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'jma']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("jurik_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the jurik_moving_average indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["jurik_moving_average"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
