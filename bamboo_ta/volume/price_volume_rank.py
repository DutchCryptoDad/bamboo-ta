# -*- coding: utf-8 -*-
# price_volume_rank.py (refactored)

import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def price_volume_rank(
    close: pd.Series,
    volume: pd.Series,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Price Volume Rank."""
    min_period = 2
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if close is None or volume is None:
        return None

    original_index = close.index
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)

    close_diff = close.diff().fillna(0)
    volume_diff = volume.diff().fillna(0)

    conditions = [
        (close_diff >= 0) & (volume_diff >= 0),
        (close_diff >= 0) & (volume_diff < 0),
        (close_diff < 0) & (volume_diff >= 0),
    ]
    values = [1, 2, 3]
    pvr = pd.Series(
        np.select(conditions, values, default=4),
        index=close.index,
        dtype=float,
    )

    name = "pvr"
    if prefix:
        name = f"{prefix}_{name}"
    pvr.name = name
    pvr.index = original_index

    fill_value = resolve_fillna(fillna)
    pvr = apply_offset_and_fill(pvr, offset=offset, fillna=fill_value)
    return pvr




price_volume_rank.__doc__ = """
Name:
    Price Volume Rank

Description:
    Price Volume Rank (PVR)

Parameters:
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``pvr``.

Column meaning + practical usage:
    pvr:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['pvr'] = bta.price_volume_rank(df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.price_volume_rank(df['close'], df['volume'])
    df['custom_price_volume_rank'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.price_volume_rank(df['close'], df['volume']).rename('price_volume_rank_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'pvr']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """
    Test function for the price_volume_rank indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the price_volume_rank indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['price_volume_rank'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test() 
