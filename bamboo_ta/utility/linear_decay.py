# -*- coding: utf-8 -*-
# linear_decay.py


def linear_decay(
    start: float, end: float, start_time: int, end_time: int, trade_time: int
) -> float:
    """Linear Decay."""
    time = max(0, trade_time - start_time)
    rate = (start - end) / (end_time - start_time)
    return max(end, start - (rate * time))


linear_decay.__doc__ = """
Name:
    Linear Decay

Description:
    A utility function that calculates a linear decay from a starting value to an ending value
        over a specified time period. The decay begins after the start_time and reaches the end value
        at end_time. This is particularly useful for time-based parameter adjustments in trading
        strategies, such as gradually reducing position sizes, dynamically adjusting stop-loss levels,
        or implementing time-based risk management.

        Linear decay follows the equation:
        value = start - (start-end)/(end_time-start_time) * (current_time-start_time)
        The function ensures that:
        1. Decay starts only after start_time (returns start value before that)
        2. Value never goes below the end value

Parameters:
    - start (float): Controls the start calculation.
    - end (float): Controls the end calculation.
    - start_time (int): Controls the start time calculation.
    - end_time (int): Controls the end time calculation.
    - trade_time (int): Controls the trade time calculation.

Returns:
    float: Calculated result described above.

Column meaning + practical usage:
    result:
        Calculated output described above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct call
    result = bta.linear_decay(100.0, 0.0, 0, 10, 5)

    # Method 2: Inspect or reuse the returned value
    result = bta.linear_decay(100.0, 0.0, 0, 10, 5)
    print(result)

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """
    Test function for the linear_decay indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the linear_decay indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['linear_decay'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
