# -*- coding: utf-8 -*-
# drop_na.py
import math
import numpy as np
import pandas as pd


def drop_na(df: pd.DataFrame) -> pd.DataFrame:
    """Drop NA."""
    df_copy = df.copy()

    # Select numeric columns
    number_cols = df_copy.select_dtypes(include=np.number).columns.tolist()

    # Replace extremely large values (greater than exp(709)) with NaN
    df_copy.loc[:, number_cols] = df_copy[number_cols].where(
        df_copy[number_cols] < math.exp(709)
    )

    # Replace zero values with NaN
    df_copy.loc[:, number_cols] = df_copy[number_cols].replace(0.0, np.nan)

    # Drop rows with any NaN values
    df_cleaned = df_copy.dropna()

    # pandas 2 materializes a generic integer Index here while pandas 3 keeps
    # a RangeIndex for a contiguous slice. Preserve the more specific caller
    # contract consistently without resetting or renumbering labels.
    if isinstance(df.index, pd.RangeIndex) and len(df_cleaned.index) > 0:
        labels = df_cleaned.index.to_numpy()
        step = df.index.step
        last_label = labels[len(labels) - 1]
        if np.array_equal(labels, np.arange(labels[0], last_label + step, step)):
            df_cleaned.index = pd.RangeIndex(
                start=int(labels[0]),
                stop=int(last_label + step),
                step=step,
                name=df.index.name,
            )

    return df_cleaned


drop_na.__doc__ = """
Name:
    Drop NA

Description:
    This utility function cleans a DataFrame by removing rows with NaN values and
        handling problematic values in numeric columns. It addresses three common issues
        in financial data:
        1. NaN (Not a Number) values which can cause calculation errors
        2. Extremely large values that might cause overflow issues in calculations
        3. Zero values which can cause division by zero errors in certain calculations
        The function is particularly useful as a pre-processing step before applying
        technical indicators or conducting analysis.

        Data cleaning is a critical step in any data analysis workflow. In financial
        time series data, missing values, zeros, and extremely large values can lead
        to errors or misleading results in technical indicators.
        This function uses a threshold of e^709 (approximately 8.22e+307) to identify
        extremely large values, which is close to the largest finite floating-point
        number in Python.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.

Returns:
    pd.DataFrame: A filtered copy with the same columns as the input and rows
    containing missing or infinite numeric values removed.

Column meaning + practical usage:
    date:
        Output component; interpret its level or state using the Description and Formula above.
    open:
        Output component; interpret its level or state using the Description and Formula above.
    high:
        Output component; interpret its level or state using the Description and Formula above.
    low:
        Output component; interpret its level or state using the Description and Formula above.
    close:
        Output component; interpret its level or state using the Description and Formula above.
    volume:
        Output component; interpret its level or state using the Description and Formula above.
    signal:
        Output component; interpret its level or state using the Description and Formula above.
    trade_signal:
        Output component; interpret its level or state using the Description and Formula above.
    indicator_col:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return a transformed or filtered DataFrame
    result = bta.drop_na(df)

    # Method 2: Inspect preserved columns and rows
    result = bta.drop_na(df)
    print(result.columns.tolist())
    print(result.tail())

    # Practical usage: continue with the returned table
    working_df = result.copy()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """
    Test function for the drop_na indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the drop_na indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['drop_na'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
