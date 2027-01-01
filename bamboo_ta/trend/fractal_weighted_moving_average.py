"""Bamboo TA calculations for fractal weighted moving average."""

# -*- coding: utf-8 -*-
# fractal_weighted_moving_average.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)


def fractal_weighted_moving_average(
    close: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Fractal Weighted Moving Average."""
    length = max(int(length), 1)
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    fibs = fibonacci_sequence(length, weighted=True)
    fwma = pd.Series(np.nan, index=close.index)

    close_values = close.to_numpy()
    fwma_values = fwma.to_numpy(copy=True)
    for i in range(length - 1, len(close)):
        window = close_values[i - length + 1 : i + 1]
        fwma_values[i] = np.sum(fibs * window)
    fwma.iloc[:] = fwma_values

    name = "fwma"
    if prefix:
        name = f"{prefix}_{name}"
    fwma.name = name

    fill_value = resolve_fillna(fillna)
    fwma = apply_offset_and_fill(fwma, offset=offset, fillna=fill_value)
    return fwma


def fibonacci_sequence(n: int, weighted: bool = False) -> np.ndarray:
    """
    Generate a Fibonacci sequence of length n

    Args:
        n (int): Length of the sequence
        weighted (bool): If True, normalize the values to sum to 1

    Returns:
        np.ndarray: Fibonacci sequence
    """
    # Handle edge cases
    if n <= 0:
        return np.array([])
    if n == 1:
        return np.array([1])

    # Start with the first two Fibonacci numbers
    sequence = [1, 1]

    # Generate the rest of the sequence
    for i in range(2, n):
        sequence.append(sequence[i - 1] + sequence[i - 2])

    # Convert to numpy array
    result = np.array(sequence)

    # Normalize if weighted
    if weighted:
        return result / np.sum(result)

    return result


fractal_weighted_moving_average.__doc__ = """
Name:
    Fractal Weighted Moving Average

Description:
    Fractal Weighted Moving Average (FWMA).

Sources:
    Bamboo TA implementation in bamboo_ta.trend.fractal_weighted_moving_average. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    fibs = fibonacci_sequence(length, weighted=True)
    fwma = pd.Series(np.nan, index=close.index)
    close_values = close.to_numpy()
    fwma_values = fwma.to_numpy(copy=True)
    fwma_values[i] = np.sum(fibs * window)
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 9 leading missing rows.

Interpretation:
    Track changes in fwma between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``fwma``.

Column meaning + practical usage:
    fwma:
        Track changes in fwma between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['fwma'] = bta.fractal_weighted_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.fractal_weighted_moving_average(df['close'])
    df['custom_fractal_weighted_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.fractal_weighted_moving_average(df['close']).rename('fractal_weighted_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.fractal_weighted_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'fwma']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("fractal_weighted_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the fractal_weighted_moving_average indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the fractal_weighted_moving_average indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["fractal_weighted_moving_average"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
