# -*- coding: utf-8 -*-
# first_crossed_below_second.py
import pandas as pd


def first_crossed_below_second(series1: pd.Series, series2: pd.Series) -> pd.Series:
    """First Crossed Below Second."""
    # Ensure both series have the same length
    if len(series1) != len(series2):
        raise ValueError("Input series must have the same length")

    # Vectorized check for crossover below
    return (series1 < series2) & (series1.shift(1) >= series2.shift(1))


first_crossed_below_second.__doc__ = """
Name:
    First Crossed Below Second

Description:
    This function checks if the first series crosses below the second series.
        It returns a boolean series where True indicates the exact candle where
        the crossover occurred. This is useful for generating trading signals
        based on indicator crossovers.
        The function performs a vectorized comparison, making it efficient for
        large datasets.

        In technical analysis, crossovers often indicate potential trading signals.
        For example, when a faster moving average crosses below a slower moving average,
        it may indicate a bearish signal.

Parameters:
    - series1 (pandas.Series): Controls the series1 calculation.
    - series2 (pandas.Series): Controls the series2 calculation.

Returns:
    pd.Series: Values named ``first_crossed_below_second``.

Column meaning + practical usage:
    first_crossed_below_second:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['first_crossed_below_second'] = bta.first_crossed_below_second(df['close'], df['open'])

    # Method 2: Named result and custom column
    result = bta.first_crossed_below_second(df['close'], df['open'])
    df['custom_first_crossed_below_second'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.first_crossed_below_second(df['close'], df['open']).rename('first_crossed_below_second_joined')
    df = df.join(joined)

    # Practical usage: select rows where the bearish crossover occurs
    bearish_crosses = df.loc[df['first_crossed_below_second']]

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """
    Test function for the first_crossed_below_second indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the first_crossed_below_second indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['first_crossed_below_second'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
