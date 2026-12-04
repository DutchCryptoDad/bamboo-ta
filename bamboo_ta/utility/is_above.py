# -*- coding: utf-8 -*-
# is_above.py

import pandas as pd
import numpy as np


def is_above(
    df: pd.DataFrame,
    column_a: str,
    column_b: str,
    as_int: bool = True
) -> pd.DataFrame:
    """Is Above Indicator."""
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

    # Calculate if series_a is above series_b
    result = series_a >= series_b

    # Convert to integer if requested
    if as_int:
        result = result.astype(int)

    # Create result column name
    result_column = f"{column_a}_above_{column_b}"

    # Add result to DataFrame
    df_copy.loc[:, result_column] = result

    return df_copy[[result_column]]


is_above.__doc__ = """
Name:
    Is Above Indicator

Description:
    Determines whether values in one series are greater than or equal to
        values in another series. This creates a binary indicator (or boolean) that
        can be used for generating signals or conditions in trading strategies.

        This indicator is useful for identifying when one indicator or price series
        crosses above another, which is often used as a bullish signal in technical analysis.
        Common applications include when a fast moving average crosses above a slow moving
        average, or when price crosses above a key indicator level.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - column_a (str): Controls the column a calculation.
    - column_b (str): Controls the column b calculation.
    - as_int (bool): Controls the as int calculation. Default is True.

Returns:
    pd.DataFrame: Columns ``close_above_close``.

Column meaning + practical usage:
    close_above_close:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['close_above_close']
    df[columns] = bta.is_above(df, 'close', 'close')

    # Method 2: Named result and individual column access
    result = bta.is_above(df, 'close', 'close')
    df['custom_close_above_close'] = result['close_above_close']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.is_above(df, 'close', 'close').add_prefix('is_above_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'close_above_close']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """
    Test function for the is_above indicator.

    This function creates a simple test DataFrame with two series
    and tests the is_above functionality.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Create a test DataFrame
        data = {
            'series_a': [10, 20, 30, 25, 15],
            'series_b': [15, 15, 25, 25, 10]
        }

        # Expected results for is_above
        expected_integer = [0, 1, 1, 0, 1]
        expected_boolean = [False, True, True, False, True]

        # Create a DataFrame with test data
        df = pd.DataFrame(data)

        # Test with as_int=True (default)
        result_int = is_above(df, 'series_a', 'series_b')

        # Test with as_int=False
        result_bool = is_above(df, 'series_a', 'series_b', as_int=False)

        # Print results
        print("Test DataFrame:")
        print(df)

        print("\nIs Above (as integers):")
        print(result_int)
        print(f"Expected: {expected_integer}")
        print(f"Matches expected: {list(result_int['series_a_above_series_b']) == expected_integer}")

        print("\nIs Above (as booleans):")
        print(result_bool)
        print(f"Expected: {expected_boolean}")
        print(f"Matches expected: {list(result_bool['series_a_above_series_b']) == expected_boolean}")

    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
