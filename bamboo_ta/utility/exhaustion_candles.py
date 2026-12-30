"""Bamboo TA calculations for exhaustion candles."""

# -*- coding: utf-8 -*-
# exhaustion_candles.py
import numpy as np
import pandas as pd
from typing import Tuple


def exhaustion_candles(
    df: pd.DataFrame, window: int = 1, multiplier: int = 1
) -> Tuple[np.ndarray, np.ndarray]:
    """Exhaustion Candles."""

    # Function to calculate average consecutive count
    def consecutive_count(consecutive_diff: np.ndarray) -> float:
        # Find indices of non-zero elements in the array
        non_zero_diff = np.where(consecutive_diff != 0)[0]

        # If fewer than two non-zero elements, return 0 as no valid calculation can be performed
        if len(non_zero_diff) < 2:
            return 0

        # Calculate and return the average distance between consecutive non-zero indices
        return np.mean(np.diff(non_zero_diff))

    consecutive_diff = np.sign(df["close"].diff()).to_numpy()
    maj_qual = np.zeros(len(df))
    min_qual = np.zeros(len(df))

    # Ensure multiplier is applied consistently
    if window == 1:
        return maj_qual, min_qual
    multiplier_values = np.full(len(df), multiplier)

    for i in range(len(df)):
        idx_range = (
            consecutive_diff[i - window + 1 : i + 1] if i >= window else consecutive_diff[: i + 1]
        )
        avg_consecutive = consecutive_count(idx_range)

        # Ensure avg_consecutive is a scalar, not an array
        if isinstance(avg_consecutive, np.ndarray):
            avg_consecutive = avg_consecutive.item()

        maj_qual[i] = (
            int(avg_consecutive * (3 * multiplier_values[i]))
            if not np.isnan(avg_consecutive)
            else 0
        )
        min_qual[i] = (
            int(avg_consecutive * (3 * multiplier_values[i]))
            if not np.isnan(avg_consecutive)
            else 0
        )

    return maj_qual, min_qual


exhaustion_candles.__doc__ = """
Name:
    Exhaustion Candles

Description:
    This function calculates values for dynamically adjusting exhaustion bands based on
        the average consecutive length of price movements in the same direction. It helps
        identify potential price exhaustion points where trends might reverse.
        The function analyzes the pattern of consecutive up and down price movements within
        a specified window and calculates quality values that can be used to set dynamic
        band widths for detecting exhaustion points.

        Exhaustion is a market condition where a trend has extended for so long that it
        becomes unsustainable and is likely to reverse. This function helps identify
        such points by calculating values based on the consistency and length of price
        movements in a particular direction.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.exhaustion_candles. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    non_zero_diff = np.where(consecutive_diff != 0)[0]
    consecutive_diff = np.sign(df['close'].diff()).to_numpy()
    idx_range = consecutive_diff[i - window + 1:i + 1] if i >= window else consecutive_diff[:i + 1]
    avg_consecutive = consecutive_count(idx_range)
    avg_consecutive = avg_consecutive.item()
    maj_qual[i] = int(avg_consecutive * (3 * multiplier_values[i])) if not np.isnan(avg_consecutive) else 0
    min_qual[i] = int(avg_consecutive * (3 * multiplier_values[i])) if not np.isnan(avg_consecutive) else 0

Availability:
    Default reference input, before filling or shifting: Part 1: Evaluate with the complete
    input required for the selected observation. Part 2: Evaluate with the complete input
    required for the selected observation.

Interpretation:
    Unpack the components in return order. Use pipeline.get_result to retrieve the complete
    tuple.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - window (int): Number of observations in the window. Default is 1.
    - multiplier (int): Scale factor for the calculated distance. Default is 1.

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
    result_1, result_2 = bta.exhaustion_candles(df)

    # Method 2: Inspect each component independently
    result_1, result_2 = bta.exhaustion_candles(df)
    print(result_1[-5:])
    print(result_2[-5:])

    # Method 3: Call through the pandas accessor
    result = df.bta.exhaustion_candles(df=df)

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("exhaustion_candles", alias="feature", df=df)
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the exhaustion_candles indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the exhaustion_candles indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["exhaustion_candles"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
