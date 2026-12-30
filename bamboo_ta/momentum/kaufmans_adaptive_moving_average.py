"""Bamboo TA calculations for kaufmans adaptive moving average."""

# -*- coding: utf-8 -*-
# kaufmans_adaptive_moving_average.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def kaufmans_adaptive_moving_average(
    close: pd.Series,
    window: int = 14,
    pow1: int = 2,
    pow2: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Kaufman's Adaptive Moving Average (KAMA)."""
    # Validate inputs
    close = verify_series(close, window)
    offset = get_offset(offset)

    if close is None:
        return

    # Calculate volatility
    close_values = close.values
    vol = pd.Series(abs(close - np.roll(close, 1)), index=close.index)

    # Calculate Efficiency Ratio
    er_num = abs(close_values - np.roll(close_values, window))
    er_den = vol.rolling(window).sum()
    efficiency_ratio = np.divide(er_num, er_den, out=np.zeros_like(er_num), where=er_den != 0)

    # Calculate Smoothing Constant
    smoothing_constant = (
        (efficiency_ratio * (2.0 / (pow1 + 1) - 2.0 / (pow2 + 1.0)) + 2 / (pow2 + 1.0)) ** 2.0
    ).values

    # Calculate KAMA iteratively
    kama = np.zeros(smoothing_constant.size)
    len_kama = len(kama)
    first_value = True

    for i in range(len_kama):
        if np.isnan(smoothing_constant[i]):
            kama[i] = np.nan
        elif first_value:
            kama[i] = close_values[i]
            first_value = False
        else:
            kama[i] = kama[i - 1] + smoothing_constant[i] * (close_values[i] - kama[i - 1])

    # Create result series
    name = f"KAMA_{window}_{pow1}_{pow2}"
    if prefix:
        name = f"{prefix}_{name}"
    result = pd.Series(kama, index=close.index, name=name)

    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


kaufmans_adaptive_moving_average.__doc__ = """
Name:
    Kaufman's Adaptive Moving Average (KAMA)

Description:
    Moving average designed to account for market noise or volatility. KAMA
        will closely follow prices when the price swings are relatively small and
        the noise is low. KAMA will adjust when the price swings widen and follow
        prices from a greater distance.

Formula:
    Efficiency Ratio (ER) = abs(Close - Close[window]) / Sum(abs(Close - Close[1]), window)
        Fastest SC = 2 / (pow1 + 1)
        Slowest SC = 2 / (pow2 + 1)
        Smoothing Constant (SC) = [ER * (Fastest SC - Slowest SC) + Slowest SC]²
        KAMA[i] = KAMA[i-1] + SC * (Close[i] - KAMA[i-1])
        This trend-following indicator can be used to identify the overall trend,
        time turning points, and filter price movements.
        Interpretation:
        - KAMA adapts to market volatility automatically
        - In trending markets: KAMA follows price closely
        - In choppy markets: KAMA smooths out noise
        - Price crossing KAMA: Potential trend changes
        - Slope of KAMA: Trend strength

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.kaufmans_adaptive_moving_average. See
    Description and More info for background and references.

Availability:
    Default reference input, before filling or shifting: 13 leading missing rows.

Interpretation:
    Track changes in KAMA_14_2_30 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - window (int): Number of observations in the window. Default is 14.
    - pow1 (int): Used in pow1 + 1. Default is 2.
    - pow2 (int): Used in pow2 + 1.0. Default is 30.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``KAMA_14_2_30``.

Column meaning + practical usage:
    KAMA_14_2_30:
        Track changes in KAMA_14_2_30 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['KAMA_14_2_30'] = bta.kaufmans_adaptive_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.kaufmans_adaptive_moving_average(df['close'])
    df['custom_kaufmans_adaptive_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.kaufmans_adaptive_moving_average(df['close']).rename('kaufmans_adaptive_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.kaufmans_adaptive_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'KAMA_14_2_30']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("kaufmans_adaptive_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/k/kama.asp
"""


def test():
    """
    Test function for the kaufmans_adaptive_moving_average indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the kaufmans_adaptive_moving_average indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["kaufmans_adaptive_moving_average"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
