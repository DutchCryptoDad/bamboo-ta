# -*- coding: utf-8 -*-
# entropy.py

import pandas as pd
import numpy as np


def entropy(
    df: pd.DataFrame,
    length: int = 10,
    base: float = 2.0,
    column: str = "close"
) -> pd.DataFrame:
    """Entropy."""
    df_copy = df.copy()

    # Ensure the DataFrame contains the required column
    if column not in df.columns:
        raise KeyError(f"DataFrame must contain '{column}' column")

    # Validate parameters
    length = int(length) if length > 0 else 10
    base = float(base) if base > 0 else 2.0

    # Get the price series
    price = df_copy[column]

    # Calculate probability distribution
    p = price / price.rolling(window=length).sum()

    # Handle edge cases where p may be 0 or negative
    valid_p = p.copy()
    valid_p.loc[valid_p <= 0] = np.nan  # Replace 0 or negative values with NaN

    # Calculate entropy with error handling
    with np.errstate(divide='ignore', invalid='ignore'):
        entropy_vals = (-valid_p * np.log(valid_p) / np.log(base)).rolling(window=length).sum()

    # Store result in DataFrame
    df_copy.loc[:, "entropy"] = entropy_vals

    return df_copy[["entropy"]]




entropy.__doc__ = """
Name:
    Entropy

Description:
    Entropy Indicator

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - length (int): Primary lookback length. Default is 10.
    - base (float): Controls the base calculation. Default is 2.0.
    - column (str): Controls the column calculation. Default is 'close'.

Returns:
    pd.DataFrame: Columns ``entropy``.

Column meaning + practical usage:
    entropy:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['entropy']
    df[columns] = bta.entropy(df)

    # Method 2: Named result and individual column access
    result = bta.entropy(df)
    df['custom_entropy'] = result['entropy']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.entropy(df).add_prefix('entropy_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'entropy']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """
    Test function for the entropy indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the entropy indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['entropy'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test() 
