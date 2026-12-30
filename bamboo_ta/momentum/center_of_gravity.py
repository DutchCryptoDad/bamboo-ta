"""Bamboo TA calculations for center of gravity."""

# -*- coding: utf-8 -*-
# center_of_gravity.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    _legacy_oscillator_result,
)


def center_of_gravity(
    close: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Center of Gravity (CG) Oscillator."""
    # Validate inputs
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    # Calculate weighted moving average (WMA) using weights 1, 2, ..., length
    # This matches the original implementation
    weights = np.arange(1, length + 1)
    weight_sum = weights.sum()  # This is length * (length + 1) / 2

    # Calculate WMA for each window
    def calculate_wma(window):
        if len(window) < length:
            return np.nan
        # Apply weights with more weight to recent prices
        return np.sum(window * weights) / weight_sum

    # Apply WMA calculation
    wma_values = close.rolling(window=length).apply(calculate_wma, raw=True)

    # Calculate Center of Gravity according to original formula
    numerator = wma_values * length * (length + 1) / 2
    denominator = close.rolling(window=length).sum()

    # Avoid division by zero
    result = numerator / denominator.replace(0, np.nan)

    # Name result with parameter
    name = f"CG_{length}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    return _legacy_oscillator_result(result, offset, fillna)


center_of_gravity.__doc__ = """
Name:
    Center of Gravity (CG) Oscillator

Description:
    The Center of Gravity (CG) oscillator was developed by John Ehlers to identify
        turning points in price with minimal lag. It uses a weighted calculation where
        recent prices receive higher weights, creating an oscillator that leads price
        action and can help identify potential reversals.
        Formula (Ehlers' original):
        Numerator = Sum(i * close[length-i+1], i=1 to length)
        Denominator = Sum(close, length)
        CG = -Numerator / Denominator
        The negative sign causes the oscillator to lead price changes. The value
        oscillates around zero, with crossovers indicating potential turning points.
        Interpretation:
        - Positive values: Price momentum shifting upward
        - Negative values: Price momentum shifting downward
        - Zero line crossovers: Potential trend changes
        - Can be used with its own signal line (previous bar value)
        The oscillator tends to lead price by a few bars, making it useful for
        anticipating reversals rather than confirming them.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.center_of_gravity. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    weights = np.arange(1, length + 1)
    weight_sum = weights.sum()
    wma_values = close.rolling(window=length).apply(calculate_wma, raw=True)
    numerator = wma_values * length * (length + 1) / 2
    denominator = close.rolling(window=length).sum()

Availability:
    Default reference input, before filling or shifting: 9 leading missing rows.

Interpretation:
    Track changes in CG_10 between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``CG_10``.

Column meaning + practical usage:
    CG_10:
        Track changes in CG_10 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['CG_10'] = bta.center_of_gravity(df['close'])

    # Method 2: Named result and custom column
    result = bta.center_of_gravity(df['close'])
    df['custom_center_of_gravity'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.center_of_gravity(df['close']).rename('center_of_gravity_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.center_of_gravity()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'CG_10']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("center_of_gravity", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    http://www.mesasoftware.com/papers/TheCGOscillator.pdf
        https://www.tradingview.com/script/yhhunbyq/
"""


def test():
    """
    Test function for the center_of_gravity indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the center_of_gravity indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["center_of_gravity"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
