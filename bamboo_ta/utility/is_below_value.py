"""Bamboo TA calculations for is below value."""

# -*- coding: utf-8 -*-
# is_below_value.py

import pandas as pd
import numpy as np


def is_below_value(
    df: pd.DataFrame, column: str, value: float, as_int: bool = True
) -> pd.DataFrame:
    """Is Below Value Indicator."""
    # Create a copy of the DataFrame to avoid modifying the original
    df_copy = df.copy()

    # Ensure the DataFrame contains the required column
    if column not in df.columns:
        raise KeyError(f"DataFrame must contain '{column}' column")

    # Validate value parameter
    if not isinstance(value, (int, float, complex)):
        raise ValueError("value must be a number (integer, float, or complex)")

    # Extract the series
    series = df_copy[column]

    # Convert values very close to zero to exactly zero
    series = series.apply(lambda x: 0 if abs(x) < np.finfo(float).eps else x)

    # Calculate if series is below value
    result = series <= value

    # Convert to integer if requested
    if as_int:
        result = result.astype(int)

    # Create result column name (replace decimal point with underscore for column name)
    value_str = str(value).replace(".", "_")
    result_column = f"{column}_below_{value_str}"

    # Add result to DataFrame
    df_copy.loc[:, result_column] = result

    return df_copy[[result_column]]


is_below_value.__doc__ = """
Name:
    Is Below Value Indicator

Description:
    Determines whether values in a series are less than or equal to
        a specified constant value. This creates a binary indicator (or boolean) that
        can be used for generating signals or conditions in trading strategies.

        This indicator is useful for identifying when a price or indicator falls below a certain
        threshold or level, which can be used for breakdown detection, overbought/oversold
        conditions, or other trading signals. It's simpler than comparing two series when
        one of the values is constant.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.is_below_value. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    series = series.apply(lambda x: 0 if abs(x) < np.finfo(float).eps else x)
    value_str = str(value).replace('.', '_')

Availability:
    Leading missing rows on the default reference input: 0
    (close_below_121_03183136944509).

Interpretation:
    Use close_below_121_03183136944509 as the Is Below Value Indicator output. Compare
    consecutive valid observations on the original candle index.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - column (str): Name of the input column.
    - value (float): Level used for comparison.
    - as_int (bool): Return integer flags for conditions. Default is True.

Returns:
    pd.DataFrame: Columns ``close_below_4285_08``.

Column meaning + practical usage:
    close_below_4285_08:
        Use close_below_121_03183136944509 as the Is Below Value Indicator output. Compare
        consecutive valid observations on the original candle index.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['close_below_4285_08']
    df[columns] = bta.is_below_value(df, 'close', 4285.08)

    # Method 2: Named result and individual column access
    result = bta.is_below_value(df, 'close', 4285.08)
    df['custom_close_below_4285_08'] = result['close_below_4285_08']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.is_below_value(df, 'close', 4285.08).add_prefix('is_below_value_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'close_below_4285_08']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.is_below_value(df=df, column='close', value=4285.08)

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("is_below_value", alias="feature", df=df, column='close', value=4285.08)
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the is_below_value indicator.

    This function creates a simple test DataFrame with price data
    and tests the is_below_value functionality.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Create a test DataFrame
        data = {"price": [95, 100, 105, 110, 100, 95]}

        # Value to test against
        test_value = 100

        # Expected results for is_below_value
        expected_integer = [1, 1, 0, 0, 1, 1]  # Note: 100 <= 100 is True
        expected_boolean = [True, True, False, False, True, True]

        # Create a DataFrame with test data
        df = pd.DataFrame(data)

        # Test with as_int=True (default)
        result_int = is_below_value(df, "price", test_value)

        # Test with as_int=False
        result_bool = is_below_value(df, "price", test_value, as_int=False)

        # Print results
        print("Test DataFrame:")
        print(df)

        print(f"\nIs Below Value {test_value} (as integers):")
        print(result_int)
        print(f"Expected: {expected_integer}")
        print(
            f"Matches expected: {list(result_int[f'price_below_{test_value}']) == expected_integer}"
        )

        print(f"\nIs Below Value {test_value} (as booleans):")
        print(result_bool)
        print(f"Expected: {expected_boolean}")
        print(
            f"Matches expected: {list(result_bool[f'price_below_{test_value}']) == expected_boolean}"
        )

        # Test with decimal value
        decimal_value = 102.5
        result_decimal = is_below_value(df, "price", decimal_value)
        print(f"\nIs Below Value {decimal_value} (decimal value):")
        print(result_decimal)

    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
