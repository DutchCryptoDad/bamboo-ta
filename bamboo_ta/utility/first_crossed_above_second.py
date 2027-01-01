"""Bamboo TA calculations for first crossed above second."""

# -*- coding: utf-8 -*-
# first_crossed_above_second.py
import pandas as pd


def first_crossed_above_second(series1: pd.Series, series2: pd.Series) -> pd.Series:
    """First Crossed Above Second."""
    # Ensure both series have the same length
    if len(series1) != len(series2):
        raise ValueError("Input series must have the same length")

    # Vectorized check for crossover above
    return (series1 > series2) & (series1.shift(1) <= series2.shift(1))


first_crossed_above_second.__doc__ = """
Name:
    First Crossed Above Second

Description:
    This function checks if the first series crosses above the second series.
        It returns a boolean series where True indicates the exact candle where
        the crossover occurred. This is useful for generating trading signals
        based on indicator crossovers.
        The function performs a vectorized comparison, making it efficient for
        large datasets.

        In technical analysis, crossovers often indicate potential trading signals.
        For example, when a faster moving average crosses above a slower moving average,
        it may indicate a bullish signal.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.first_crossed_above_second. See Description
    and More info for background and references.

Formula:
    This function checks if the first series crosses above the second series.

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in close between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - series1 (pandas.Series): First input aligned to the comparison index.
    - series2 (pandas.Series): Second input aligned to the comparison index.

Returns:
    pd.Series: Values named ``first_crossed_above_second``.

Column meaning + practical usage:
    first_crossed_above_second:
        Track changes in close between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['first_crossed_above_second'] = bta.first_crossed_above_second(df['close'], df['open'])

    # Method 2: Named result and custom column
    result = bta.first_crossed_above_second(df['close'], df['open'])
    df['custom_first_crossed_above_second'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.first_crossed_above_second(df['close'], df['open']).rename('first_crossed_above_second_joined')
    df = df.join(joined)

    # Practical usage: select rows where the bullish crossover occurs
    bullish_crosses = df.loc[df['first_crossed_above_second']]

    # Method 4: Call through the pandas accessor
    result = df.bta.first_crossed_above_second(series1=df['close'], series2=df['open'])

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("first_crossed_above_second", alias="feature", series1=df['close'], series2=df['open'])
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the first_crossed_above_second indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the first_crossed_above_second indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["first_crossed_above_second"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
