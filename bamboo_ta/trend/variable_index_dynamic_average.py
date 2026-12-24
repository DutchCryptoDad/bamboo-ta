"""Variable Index Dynamic Average indicator (Series-first API)."""
import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def variable_index_dynamic_average(
    close: pd.Series,
    *,
    length: int = 14,
    drift: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Variable Index Dynamic Average (VIDYA)."""
    length = max(int(length), 1)
    drift = max(int(drift), 1)

    close = verify_series(close, length + drift)
    if close is None:
        return None

    offset = get_offset(offset)

    momentum = close.diff(drift)
    pos_momentum = momentum.clip(lower=0)
    neg_momentum = (-momentum).clip(lower=0)

    sum_pos = pos_momentum.rolling(window=length).sum()
    sum_neg = neg_momentum.rolling(window=length).sum()
    total = sum_pos + sum_neg

    cmo = (100 * (sum_pos - sum_neg) / total).fillna(0.0)
    volatility_index = cmo.abs() / 100.0

    alpha = 2.0 / (length + 1.0)
    vidya = pd.Series(index=close.index, dtype=float)
    vidya.iloc[0] = close.iloc[0]

    volatility_index_values = volatility_index.to_numpy()
    vidya_values = vidya.to_numpy(copy=True)
    close_values = close.to_numpy()
    for i in range(1, len(close)):
        vi = volatility_index_values[i]
        prev = vidya_values[i - 1]
        if pd.notna(vi):
            adaptive_alpha = alpha * vi
            vidya_values[i] = adaptive_alpha * close_values[i] + (1 - adaptive_alpha) * prev
        else:
            vidya_values[i] = prev
    vidya.iloc[:] = vidya_values

    result = pd.DataFrame({"vidya": vidya}, index=close.index)

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


variable_index_dynamic_average.__doc__ = """
Name:
    Variable Index Dynamic Average (VIDYA)

Description:
    Adaptive EMA that scales its smoothing constant by the absolute Chande Momentum
        Oscillator (CMO). High volatility boosts responsiveness; low volatility damps changes.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - drift (int): Controls the drift calculation. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``vidya``.

Column meaning + practical usage:
    vidya:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['vidya']
    df[columns] = bta.variable_index_dynamic_average(df['close'])

    # Method 2: Named result and individual column access
    result = bta.variable_index_dynamic_average(df['close'])
    df['custom_vidya'] = result['vidya']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.variable_index_dynamic_average(df['close']).add_prefix('variable_index_dynamic_average_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.variable_index_dynamic_average()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'vidya']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """
    Test function for the variable_index_dynamic_average indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the variable_index_dynamic_average indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['variable_index_dynamic_average'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
