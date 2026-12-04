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

Parameters:
    - consecutive_diff (numpy.ndarray): Controls the consecutive diff calculation.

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
        test_indicator(globals()['consecutive_count_wrapper'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
