# -*- coding: utf-8 -*-
# relative_volatility_index.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def relative_volatility_index(
    close: pd.Series,
    high: pd.Series | None = None,
    low: pd.Series | None = None,
    length: int = 14,
    scalar: float = 100.0,
    refined: bool = False,
    thirds: bool = False,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Relative Volatility Index."""
    min_period = max(length, 2)
    close = verify_series(close, min_period)
    high = verify_series(high, min_period) if refined or thirds else None
    low = verify_series(low, min_period) if refined or thirds else None
    offset = get_offset(offset)

    if close is None:
        return None
    if (refined or thirds) and (high is None or low is None):
        return None

    def _calculate_rvi(source: pd.Series) -> pd.Series:
        std = source.rolling(window=length).std()
        diff = source.diff()
        pos = pd.Series(np.where(diff > 0, 1, 0), index=source.index)
        neg = pd.Series(np.where(diff <= 0, 1, 0), index=source.index)
        pos_std = pos * std
        neg_std = neg * std
        pos_avg = pos_std.ewm(span=length, adjust=False).mean()
        neg_avg = neg_std.ewm(span=length, adjust=False).mean()
        denominator = pos_avg + neg_avg
        return scalar * pos_avg / denominator

    if refined:
        rvi_values = 0.5 * (_calculate_rvi(high) + _calculate_rvi(low))
        name = "rvi_r"
    elif thirds:
        rvi_values = (_calculate_rvi(high) + _calculate_rvi(low) + _calculate_rvi(close)) / 3.0
        name = "rvi_t"
    else:
        rvi_values = _calculate_rvi(close)
        name = "rvi"

    if prefix:
        name = f"{prefix}_{name}"
    rvi_values.name = name

    fill_value = resolve_fillna(fillna)
    rvi_values = apply_offset_and_fill(rvi_values, offset=offset, fillna=fill_value)
    return rvi_values




relative_volatility_index.__doc__ = """
Name:
    Relative Volatility Index

Description:
    Relative Volatility Index (RVI)

Parameters:
    - close (pandas.Series): Closing prices.
    - high (pandas.Series | None): High prices. Default is None.
    - low (pandas.Series | None): Low prices. Default is None.
    - length (int): Primary lookback length. Default is 14.
    - scalar (float): Controls the scalar calculation. Default is 100.0.
    - refined (bool): Controls the refined calculation. Default is False.
    - thirds (bool): Controls the thirds calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``rvi``.

Column meaning + practical usage:
    rvi:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['rvi'] = bta.relative_volatility_index(df['close'])

    # Method 2: Named result and custom column
    result = bta.relative_volatility_index(df['close'])
    df['custom_relative_volatility_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.relative_volatility_index(df['close']).rename('relative_volatility_index_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.relative_volatility_index()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'rvi']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """
    Test function for the relative_volatility_index indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the relative_volatility_index indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['relative_volatility_index'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test() 
