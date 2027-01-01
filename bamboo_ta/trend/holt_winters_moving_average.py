"""Bamboo TA calculations for holt winters moving average."""

# -*- coding: utf-8 -*-
# holt_winters_moving_average.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)


def holt_winters_moving_average(
    close: pd.Series,
    alpha: float = 0.2,
    beta: float = 0.1,
    gamma: float = 0.1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Holt-Winters Moving Average (HWMA)."""
    close = verify_series(close, 1)
    offset = get_offset(offset)

    if close is None:
        return None

    alpha = float(alpha) if 0 < alpha < 1 else 0.2
    beta = float(beta) if 0 < beta < 1 else 0.1
    gamma = float(gamma) if 0 < gamma < 1 else 0.1

    last_a = 0.0
    last_v = 0.0
    last_f = close.iloc[0]

    hwma_values = np.empty(len(close))
    hwma_values[:] = np.nan

    for i in range(len(close)):
        current_price = close.iloc[i]
        f = (1.0 - alpha) * (last_f + last_v + 0.5 * last_a) + alpha * current_price
        v = (1.0 - beta) * (last_v + last_a) + beta * (f - last_f)
        a = (1.0 - gamma) * last_a + gamma * (v - last_v)
        hwma_values[i] = f + v + 0.5 * a
        last_a, last_f, last_v = a, f, v

    hwma = pd.Series(hwma_values, index=close.index)
    name = "hwma"
    if prefix:
        name = f"{prefix}_{name}"
    hwma.name = name

    fill_value = resolve_fillna(fillna)
    hwma = apply_offset_and_fill(hwma, offset=offset, fillna=fill_value)
    return hwma


holt_winters_moving_average.__doc__ = """
Name:
    Holt-Winters Moving Average (HWMA)

Description:
    A triple exponential smoothing moving average that accounts for level, trend, and
        seasonality components using three smoothing factors (alpha, beta, gamma).

Sources:
    Bamboo TA implementation in bamboo_ta.trend.holt_winters_moving_average. See Description
    and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    alpha = float(alpha) if 0 < alpha < 1 else 0.2
    beta = float(beta) if 0 < beta < 1 else 0.1
    gamma = float(gamma) if 0 < gamma < 1 else 0.1
    f = (1.0 - alpha) * (last_f + last_v + 0.5 * last_a) + alpha * current_price
    v = (1.0 - beta) * (last_v + last_a) + beta * (f - last_f)
    a = (1.0 - gamma) * last_a + gamma * (v - last_v)
    hwma_values[i] = f + v + 0.5 * a
    hwma = pd.Series(hwma_values, index=close.index)

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in hwma between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - alpha (float): Used in 1.0 - alpha. Default is 0.2.
    - beta (float): Used in 1.0 - beta. Default is 0.1.
    - gamma (float): Used in 1.0 - gamma. Default is 0.1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``hwma``.

Column meaning + practical usage:
    hwma:
        Track changes in hwma between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['hwma'] = bta.holt_winters_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.holt_winters_moving_average(df['close'])
    df['custom_holt_winters_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.holt_winters_moving_average(df['close']).rename('holt_winters_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.holt_winters_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'hwma']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("holt_winters_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the holt_winters_moving_average indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["holt_winters_moving_average"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
