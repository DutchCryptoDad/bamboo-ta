"""Bamboo TA calculations for coppock curve."""

# -*- coding: utf-8 -*-
# coppock_curve.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta._rolling import _rolling_reduce
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    _legacy_oscillator_result,
)


def coppock_curve(
    close: pd.Series,
    length: int = 10,
    fast: int = 11,
    slow: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Coppock Curve."""
    # Validate inputs
    min_period = max(length, slow)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    # Calculate Rate of Change for fast and slow periods
    # pct_change(n) = (close[t] / close[t-n]) - 1
    fast_roc = close.pct_change(fast) * 100
    slow_roc = close.pct_change(slow) * 100

    # Sum the ROC values
    total_roc = fast_roc + slow_roc

    # Apply weighted moving average to the sum
    # Weights: 1, 2, 3, ..., length (more weight to recent values)
    weights = np.arange(1, length + 1)
    result = _rolling_reduce(
        total_roc, length, lambda rows: (rows * weights).sum(axis=1) / weights.sum()
    )

    # Name result with parameters
    name = f"COPPOCK_{length}_{fast}_{slow}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    return _legacy_oscillator_result(result, offset, fillna)


coppock_curve.__doc__ = """
Name:
    Coppock Curve

Description:
    The Coppock Curve is a long-term price momentum indicator developed by Edwin
            Sedgwick Coppock. It was originally designed for monthly analysis of equity
            indices, intended to identify major bottoms in the stock market. The indicator
            uses rate of change and a weighted moving average to identify long-term trend changes.

Formula:
    Fast_ROC = (Close / Close[fast] - 1) * 100
            Slow_ROC = (Close / Close[slow] - 1) * 100
            Coppock = WMA(Fast_ROC + Slow_ROC, length)
            Where WMA is a weighted moving average with linearly increasing weights
            (1, 2, 3, ..., length) giving more weight to recent values.
            Interpretation:
            - Positive values: Bullish momentum
            - Negative values: Bearish momentum
            - Crossing above zero: Buy signal (especially from deeply negative values)
            - Crossing below zero: Sell signal (less commonly used)
            - The indicator is particularly effective at identifying major market bottoms
            Originally designed for monthly data but can be applied to any timeframe.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.coppock_curve. See Description and More
    info for background and references.

Availability:
    Default reference input, before filling or shifting: 23 leading missing rows.

Interpretation:
    Track changes in COPPOCK_10_11_14 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - fast (int): Fast window in bars. Default is 11.
    - slow (int): Slow window in bars. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``COPPOCK_10_11_14``.

Column meaning + practical usage:
    COPPOCK_10_11_14:
        Track changes in COPPOCK_10_11_14 between valid observations. Preserve missing values
        when comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['COPPOCK_10_11_14'] = bta.coppock_curve(df['close'])

    # Method 2: Named result and custom column
    result = bta.coppock_curve(df['close'])
    df['custom_coppock_curve'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.coppock_curve(df['close']).rename('coppock_curve_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.coppock_curve()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'COPPOCK_10_11_14']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("coppock_curve", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://en.wikipedia.org/wiki/Coppock_curve
            https://www.investopedia.com/terms/c/coppockcurve.asp
"""


def test():
    """
    Test function for the coppock_curve indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the coppock_curve indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["coppock_curve"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
