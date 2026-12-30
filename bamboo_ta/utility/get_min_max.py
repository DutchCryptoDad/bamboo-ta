"""Bamboo TA calculations for get min max."""

# -*- coding: utf-8 -*-
# get_min_max.py
import numpy as np
import pandas as pd


def get_min_max(series1: pd.Series, series2: pd.Series, function: str = "min") -> pd.Series:
    """Get Min Max."""
    index = series1.index if isinstance(series1, pd.Series) else None
    series1 = np.array(series1)
    series2 = np.array(series2)

    if function == "min":
        output = np.amin([series1, series2], axis=0)
    elif function == "max":
        output = np.amax([series1, series2], axis=0)
    else:
        raise ValueError('"function" variable should be "min" or "max"')

    return pd.Series(output, index=index)


get_min_max.__doc__ = """
Name:
    Get Min Max

Description:
    This utility function compares two data series element by element and returns
        either the minimum or maximum value at each position, depending on the specified
        function parameter.
        It's particularly useful when you need to create support/resistance lines,
        determine price extremes, or compare different indicators.

        This function uses NumPy's efficient array operations to quickly process
        large datasets without loops.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.get_min_max. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    series1 = np.array(series1)
    series2 = np.array(series2)

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    This utility function compares two data series element by element and returns

Parameters:
    - series1 (pandas.Series): First input aligned to the comparison index.
    - series2 (pandas.Series): Second input aligned to the comparison index.
    - function (str): Used in function == 'min'. Default is 'min'.

Returns:
    pd.Series: Values named ``get_min_max``.

Column meaning + practical usage:
    get_min_max:
        This utility function compares two data series element by element and returns

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['get_min_max'] = bta.get_min_max(df['close'], df['open'])

    # Method 2: Named result and custom column
    result = bta.get_min_max(df['close'], df['open'])
    df['custom_get_min_max'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.get_min_max(df['close'], df['open']).rename('get_min_max_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'get_min_max']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.get_min_max(series1=df['close'], series2=df['open'])

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("get_min_max", alias="feature", series1=df['close'], series2=df['open'])
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the get_min_max indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the get_min_max indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["get_min_max"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
