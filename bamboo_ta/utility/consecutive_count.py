"""Bamboo TA calculations for consecutive count."""

# -*- coding: utf-8 -*-
# consecutive_count.py
import numpy as np
import pandas as pd


def consecutive_count(consecutive_diff: np.ndarray) -> float:
    """Consecutive Count."""
    # Find indices of non-zero elements in the array
    non_zero_diff = np.where(consecutive_diff != 0)[0]

    # If fewer than two non-zero elements, return 0 as no valid calculation can be performed
    if len(non_zero_diff) < 2:
        return 0

    # Calculate and return the average distance between consecutive non-zero indices
    return np.mean(np.diff(non_zero_diff))


consecutive_count.__doc__ = """
Name:
    Consecutive Count

Description:
    Calculates the average distance between non-zero elements in an array. Useful for
        measuring the cadence of trading signals, breakout events, or any binary series.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.consecutive_count. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    non_zero_diff = np.where(consecutive_diff != 0)[0]

Availability:
    Default reference input, before filling or shifting: Evaluate with the complete input
    required for the selected observation.

Interpretation:
    The result summarizes the supplied inputs. Recompute on a truncated sample for a
    historical observation.

Parameters:
    - consecutive_diff (numpy.ndarray): Used in consecutive_diff != 0.

Returns:
    float: Calculated result described above.

Column meaning + practical usage:
    result:
        Calculated output described above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct call
    result = bta.consecutive_count(df['close'].to_numpy())

    # Method 2: Inspect or reuse the returned value
    result = bta.consecutive_count(df['close'].to_numpy())
    print(result)

    # Method 3: Call through the pandas accessor
    result = df.bta.consecutive_count(consecutive_diff=df['close'].to_numpy())

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("consecutive_count", alias="feature", consecutive_diff=df['close'].to_numpy())
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the consecutive_count indicator.
    """
    try:
        from bamboo_ta import test_indicator

        # Create a wrapper function that returns a DataFrame
        def consecutive_count_wrapper(df):
            # Create a sample array from the DataFrame
            sample_array = df["close"].diff().fillna(0).values

            # Call the actual function
            result = consecutive_count(sample_array)

            # Return as DataFrame for test_indicator compatibility
            return pd.DataFrame({"consecutive_count": [result]})

        # Test using the wrapper
        test_indicator(globals()["consecutive_count_wrapper"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
