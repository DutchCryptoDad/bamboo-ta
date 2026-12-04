"""Vertical Horizontal Filter indicator (Series-first API)."""
import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def vertical_horizontal_filter(
    close: pd.Series,
    *,
    length: int = 28,
    drift: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Vertical Horizontal Filter (VHF)."""
    length = max(int(length), 1)
    drift = max(int(drift), 1)

    close = verify_series(close, length + drift)
    if close is None:
        return None

    offset = get_offset(offset)

    highest_close = close.rolling(window=length).max()
    lowest_close = close.rolling(window=length).min()
    numerator = (highest_close - lowest_close).abs()

    price_changes = close.diff(drift).abs()
    denominator = price_changes.rolling(window=length).sum()
    vhf = numerator / denominator

    result = pd.DataFrame({"vhf": vhf}, index=close.index)

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


vertical_horizontal_filter.__doc__ = """
Name:
    Vertical Horizontal Filter (VHF)

Description:
    Measures the ratio between directional movement (highest-lowest range) and the sum
        of absolute price changes to classify trending vs. ranging regimes.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 28.
    - drift (int): Controls the drift calculation. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``vhf``.

Column meaning + practical usage:
    vhf:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['vhf']
    df[columns] = bta.vertical_horizontal_filter(df['close'])

    # Method 2: Named result and individual column access
    result = bta.vertical_horizontal_filter(df['close'])
    df['custom_vhf'] = result['vhf']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.vertical_horizontal_filter(df['close']).add_prefix('vertical_horizontal_filter_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.vertical_horizontal_filter()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'vhf']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """
    Test function for the vertical_horizontal_filter indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the vertical_horizontal_filter indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['vertical_horizontal_filter'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test() 
