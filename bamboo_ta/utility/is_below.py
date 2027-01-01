"""Bamboo TA calculations for is below."""

# -*- coding: utf-8 -*-
# is_below.py

import pandas as pd
import numpy as np


def is_below(df: pd.DataFrame, column_a: str, column_b: str, as_int: bool = True) -> pd.DataFrame:
    """Is Below Indicator."""
    # Create a copy of the DataFrame to avoid modifying the original
    df_copy = df.copy()

    # Ensure the DataFrame contains the required columns
    if column_a not in df.columns:
        raise KeyError(f"DataFrame must contain '{column_a}' column")
    if column_b not in df.columns:
        raise KeyError(f"DataFrame must contain '{column_b}' column")

    # Extract the series
    series_a = df_copy[column_a]
    series_b = df_copy[column_b]

    # Convert values very close to zero to exactly zero
    series_a = series_a.apply(lambda x: 0 if abs(x) < np.finfo(float).eps else x)
    series_b = series_b.apply(lambda x: 0 if abs(x) < np.finfo(float).eps else x)

    # Calculate if series_a is below series_b
    result = series_a <= series_b

    # Convert to integer if requested
    if as_int:
        result = result.astype(int)

    # Create result column name
    result_column = f"{column_a}_below_{column_b}"

    # Add result to DataFrame
    df_copy.loc[:, result_column] = result

    return df_copy[[result_column]]


is_below.__doc__ = """
Name:
    Is Below Indicator

Description:
    Determines whether values in one series are less than or equal to
        values in another series. This creates a binary indicator (or boolean) that
        can be used for generating signals or conditions in trading strategies.

        This indicator is useful for identifying when one indicator or price series
        falls below another, which is often used as a bearish signal in technical analysis.
        Common applications include when a fast moving average crosses below a slow moving
        average, or when price falls below a key support level or indicator.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.is_below. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    series_a = series_a.apply(lambda x: 0 if abs(x) < np.finfo(float).eps else x)
    series_b = series_b.apply(lambda x: 0 if abs(x) < np.finfo(float).eps else x)

Availability:
    Leading missing rows on the default reference input: 0
    (close_below_indicator_col).

Interpretation:
    Use close_below_indicator_col as the Is Below Indicator output. Compare consecutive valid
    observations on the original candle index.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - column_a (str): First column to compare.
    - column_b (str): Second column to compare.
    - as_int (bool): Return integer flags for conditions. Default is True.

Returns:
    pd.DataFrame: Columns ``close_below_close``.

Column meaning + practical usage:
    close_below_close:
        Use close_below_indicator_col as the Is Below Indicator output. Compare consecutive
        valid observations on the original candle index.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['close_below_close']
    df[columns] = bta.is_below(df, 'close', 'close')

    # Method 2: Named result and individual column access
    result = bta.is_below(df, 'close', 'close')
    df['custom_close_below_close'] = result['close_below_close']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.is_below(df, 'close', 'close').add_prefix('is_below_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'close_below_close']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.is_below(df=df, column_a='close', column_b='close')

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("is_below", alias="feature", df=df, column_a='close', column_b='close')
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the is_below indicator.

    This function creates a simple test DataFrame with two series
    and tests the is_below functionality.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Create a test DataFrame
        data = {"series_a": [10, 20, 30, 25, 15], "series_b": [15, 15, 25, 25, 10]}

        # Expected results for is_below
        expected_integer = [1, 0, 0, 0, 0]
        expected_boolean = [True, False, False, False, False]

        # Create a DataFrame with test data
        df = pd.DataFrame(data)

        # Test with as_int=True (default)
        result_int = is_below(df, "series_a", "series_b")

        # Test with as_int=False
        result_bool = is_below(df, "series_a", "series_b", as_int=False)

        # Print results
        print("Test DataFrame:")
        print(df)

        print("\nIs Below (as integers):")
        print(result_int)
        print(f"Expected: {expected_integer}")
        print(
            f"Matches expected: {list(result_int['series_a_below_series_b']) == expected_integer}"
        )

        print("\nIs Below (as booleans):")
        print(result_bool)
        print(f"Expected: {expected_boolean}")
        print(
            f"Matches expected: {list(result_bool['series_a_below_series_b']) == expected_boolean}"
        )

        # Add test for the equal case (should be counted as "below" since we use <=)
        data_equal = {
            "price": [10, 20, 30, 40, 50],
            "level": [10, 20, 30, 40, 50],  # Exactly equal
        }
        df_equal = pd.DataFrame(data_equal)
        result_equal = is_below(df_equal, "price", "level")
        print("\nTesting with equal values (should all be 1/True):")
        print(result_equal)
        print(f"All values are 1: {all(result_equal['price_below_level'] == 1)}")

    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
