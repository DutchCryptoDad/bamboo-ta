"""Bamboo TA calculations for exhaustion lengths."""

# -*- coding: utf-8 -*-
# exhaustion_lengths.py
import numpy as np
import pandas as pd
from typing import Tuple
from scipy.signal import argrelextrema


def exhaustion_lengths(df: pd.DataFrame) -> Tuple[int, int]:
    """Exhaustion Lengths."""
    # Find relative maxima (peaks) and minima (valleys) in the 'high' and 'low' columns
    high_indices = argrelextrema(df["high"].to_numpy(), np.greater)[0]
    low_indices = argrelextrema(df["low"].to_numpy(), np.less)[0]

    # If there are fewer than two peaks or valleys, return zero
    if len(high_indices) < 2 or len(low_indices) < 2:
        return 0, 0

    # Calculate average and standard deviation of distances between peaks and valleys
    avg_peak_distance = np.mean(np.diff(high_indices))
    std_peak_distance = np.std(np.diff(high_indices))
    avg_valley_distance = np.mean(np.diff(low_indices))
    std_valley_distance = np.std(np.diff(low_indices))

    # Determine major and minor lengths using average + standard deviation
    maj_len = int(avg_peak_distance + std_peak_distance)
    min_len = int(avg_valley_distance + std_valley_distance)

    return maj_len, min_len


exhaustion_lengths.__doc__ = """
Name:
    Exhaustion Lengths

Description:
    This function calculates the average distances between price peaks and valleys
        to help determine appropriate lengths for exhaustion bands. It identifies relative
        maxima in the 'high' prices and relative minima in the 'low' prices, then calculates
        the average distance between consecutive peaks and valleys, plus their standard
        deviations.
        These values can be used to dynamically adjust exhaustion bands based on the
        natural cycles present in the price data.

        Price action often follows cyclical patterns where peaks and troughs occur at
        somewhat regular intervals. By measuring the average distance between these
        extremes, traders can better calibrate indicators to match the natural rhythm
        of the market being analyzed.
        The function uses scipy's argrelextrema to find local maxima and minima in the
        price series, then calculates statistics about their spacing.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.exhaustion_lengths. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    high_indices = argrelextrema(df['high'].to_numpy(), np.greater)[0]
    low_indices = argrelextrema(df['low'].to_numpy(), np.less)[0]
    avg_peak_distance = np.mean(np.diff(high_indices))
    std_peak_distance = np.std(np.diff(high_indices))
    avg_valley_distance = np.mean(np.diff(low_indices))
    std_valley_distance = np.std(np.diff(low_indices))
    maj_len = int(avg_peak_distance + std_peak_distance)
    min_len = int(avg_valley_distance + std_valley_distance)

Availability:
    Default reference input, before filling or shifting: Part 1: Evaluate with the complete
    input required for the selected observation. Part 2: Evaluate with the complete input
    required for the selected observation.

Interpretation:
    Unpack the components in return order. Use pipeline.get_result to retrieve the complete
    tuple.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.

Returns:
    tuple: Columns ``result_1``, ``result_2``.

Column meaning + practical usage:
    result_1:
        Unpack the components in return order. Use pipeline.get_result to retrieve the complete
        tuple.
    result_2:
        Unpack the components in return order. Use pipeline.get_result to retrieve the complete
        tuple.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Unpack the returned components
    result_1, result_2 = bta.exhaustion_lengths(df)

    # Method 2: Inspect each component independently
    result_1, result_2 = bta.exhaustion_lengths(df)
    print(result_1)
    print(result_2)

    # Method 3: Call through the pandas accessor
    result = df.bta.exhaustion_lengths(df=df)

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("exhaustion_lengths", alias="feature", df=df)
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the exhaustion_lengths indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the exhaustion_lengths indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["exhaustion_lengths"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
