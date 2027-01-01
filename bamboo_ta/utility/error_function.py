"""Bamboo TA calculations for error function."""

# -*- coding: utf-8 -*-
# error_function.py

import pandas as pd
import numpy as np


def error_function(
    df: pd.DataFrame, length: int = 30, min_periods: int = None, column: str = "close"
) -> pd.DataFrame:
    """Error Function (erf)."""
    df_copy = df.copy()

    # Ensure the DataFrame contains the required column
    if column not in df.columns:
        raise KeyError(f"DataFrame must contain '{column}' column")

    # Validate parameters
    if length <= 0:
        raise ValueError("Length must be greater than 0")

    # Set min_periods to length if not specified
    if min_periods is None:
        min_periods = length

    # Define the erf calculation function
    def calc_erf(x):
        """Error Function erf(x) implementation
        The algorithm comes from Handbook of Mathematical Functions, formula 7.1.26.
        """
        # Save the sign of x
        sign = 1 if x >= 0 else -1
        x = abs(x)

        # Constants from the approximation formula
        a1 = 0.254829592
        a2 = -0.284496736
        a3 = 1.421413741
        a4 = -1.453152027
        a5 = 1.061405429
        p = 0.3275911

        # A&S formula 7.1.26
        t = 1.0 / (1.0 + p * x)
        y = 1.0 - (((((a5 * t + a4) * t) + a3) * t + a2) * t + a1) * t * np.exp(-x * x)
        return sign * y  # erf(-x) = -erf(x)

    # Apply the erf function to the rolling standardized values
    def apply_erf(series):
        if len(series) < min_periods:
            return np.nan

        # Standardize the last value in the window
        # For partial windows keep pandas' missing-value reduction order.
        values = pd.Series(series) if np.isnan(series).any() else series
        deviation = np.std(values)
        if deviation > 0:
            standardized = (series[-1] - np.mean(values)) / deviation
            return calc_erf(standardized)

        return np.nan

    # Apply the calculation to rolling windows
    df_copy.loc[:, f"erf_{length}"] = (
        df_copy[column].rolling(window=length, min_periods=min_periods).apply(apply_erf, raw=True)
    )

    return df_copy[[f"erf_{length}"]]


error_function.__doc__ = """
Name:
    Error Function (erf)

Description:
    Applies the error function (erf) to rolling standardized values of a price series.
        The error function, also called the Gauss error function, is a special function
        of sigmoid shape that occurs in probability, statistics, and partial differential
        equations. It is defined as:
        erf(x) = (2/√π) ∫(0 to x) e^(-t²) dt
        In this implementation, we:
        1. Take a rolling window of the specified length
        2. Standardize the latest value in the window
        3. Apply the error function to this standardized value
        This provides a measure of how many standard deviations the current price
        is from the mean, transformed through the erf function to range between -1 and 1.

        https://en.wikipedia.org/wiki/Error_function

Sources:
    Bamboo TA implementation in bamboo_ta.utility.error_function. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    sign = 1 if x >= 0 else -1
    x = abs(x)
    t = 1.0 / (1.0 + p * x)
    y = 1.0 - ((((a5 * t + a4) * t + a3) * t + a2) * t + a1) * t * np.exp(-x * x)
    deviation = np.std(values)
    standardized = (series[-1] - np.mean(values)) / deviation
    df_copy.loc[:, f'erf_{length}'] = df_copy[column].rolling(window=length, min_periods=min_periods).apply(apply_erf, raw=True)

Availability:
    Leading missing rows on the default reference input: 29
    (erf_30).

Interpretation:
    Use erf_30 as the Error Function (erf) output. Compare consecutive valid observations on
    the original candle index.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - length (int): Primary lookback length. Default is 30.
    - min_periods (int): Minimum observations required for a valid window. Default is None.
    - column (str): Name of the input column. Default is 'close'.

Returns:
    pd.DataFrame: Columns ``erf_30``.

Column meaning + practical usage:
    erf_30:
        Use erf_30 as the Error Function (erf) output. Compare consecutive valid observations on
        the original candle index.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['erf_30']
    df[columns] = bta.error_function(df)

    # Method 2: Named result and individual column access
    result = bta.error_function(df)
    df['custom_erf_30'] = result['erf_30']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.error_function(df).add_prefix('error_function_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'erf_30']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.error_function(df=df)

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("error_function", alias="feature", df=df)
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://en.wikipedia.org/wiki/Error_function
"""


def test():
    """
    Test function for the error_function indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the error_function indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["error_function"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
