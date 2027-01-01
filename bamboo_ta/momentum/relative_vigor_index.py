"""Bamboo TA calculations for relative vigor index."""

# -*- coding: utf-8 -*-
# relative_vigor_index.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta._rolling import _rolling_reduce
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def relative_vigor_index(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    swma_length: int = 4,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Relative Vigor Index (RVI)."""
    min_period = length + swma_length
    open_ = verify_series(open_, min_period)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if open_ is None or high is None or low is None or close is None:
        return None

    close_open_range = close - open_
    high_low_range = high - low

    high_low_range = high_low_range.replace(0, np.nan)

    co_swma = symmetrically_weighted_ma(close_open_range, swma_length)
    hl_swma = symmetrically_weighted_ma(high_low_range, swma_length)

    co_sum = co_swma.rolling(window=length).sum()
    hl_sum = hl_swma.rolling(window=length).sum()

    rvi = co_sum / hl_sum
    signal = symmetrically_weighted_ma(rvi, swma_length)

    columns = {
        f"RVI_{length}_{swma_length}": rvi,
        f"RVISIGNAL_{length}_{swma_length}": signal,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


def symmetrically_weighted_ma(series, length):
    """
    Calculate Symmetrically Weighted Moving Average

    This is a weighted moving average where the weights are symmetric and sum to 1.
    For example, with length=4, the weights are [1/6, 2/6, 2/6, 1/6].
    """
    weights = None
    if length == 4:  # Most common case
        weights = np.array([1 / 6, 2 / 6, 2 / 6, 1 / 6])
    else:
        # Generate symmetric weights for any length
        half = length // 2
        if length % 2 == 0:  # Even length
            weights = np.concatenate([np.arange(1, half + 1), np.arange(half, 0, -1)])
        else:  # Odd length
            mid = (length + 1) // 2
            weights = np.concatenate(
                [np.arange(1, mid), np.array([mid]), np.arange(mid - 1, 0, -1)]
            )
        weights = weights / weights.sum()  # Normalize to sum to 1

    # Apply the weighted moving average
    result = _rolling_reduce(series, length, lambda rows: (rows * weights).sum(axis=1))
    return result


relative_vigor_index.__doc__ = """
Name:
    Relative Vigor Index (RVI)

Description:
    The Relative Vigor Index (RVI) measures the tendency of prices to close higher
        than they open in uptrends and to close lower in downtrends. It applies a
        Symmetrically Weighted Moving Average (SWMA) to both the close-open range and
        the high-low range, then computes their rolling sums to produce the oscillator.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.relative_vigor_index. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = length + swma_length
    close_open_range = close - open_
    high_low_range = high - low
    high_low_range = high_low_range.replace(0, np.nan)
    co_swma = symmetrically_weighted_ma(close_open_range, swma_length)
    hl_swma = symmetrically_weighted_ma(high_low_range, swma_length)
    co_sum = co_swma.rolling(window=length).sum()
    hl_sum = hl_swma.rolling(window=length).sum()

Availability:
    Leading missing rows on the default reference input: 16
    (RVI_14_4); 19 (RVISIGNAL_14_4).

Interpretation:
    Read RVI_14_4 alongside RVISIGNAL_14_4 on the same row. The individual fields are
    described below.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - swma_length (int): SWMA window in bars. Default is 4.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``RVI_14_4``, ``RVISIGNAL_14_4``.

Column meaning + practical usage:
    RVI_14_4:
        RVI (Relative Vigor Index (RVI)). Access this field with result['RVI_14_4'].
    RVISIGNAL_14_4:
        RVISIGNAL (Relative Vigor Index (RVI)). Access this field with result['RVISIGNAL_14_4'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['RVI_14_4', 'RVISIGNAL_14_4']
    df[columns] = bta.relative_vigor_index(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.relative_vigor_index(df['open'], df['high'], df['low'], df['close'])
    df['custom_RVI_14_4'] = result['RVI_14_4']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.relative_vigor_index(df['open'], df['high'], df['low'], df['close']).add_prefix('relative_vigor_index_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.relative_vigor_index()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'RVI_14_4']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("relative_vigor_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the relative_vigor_index indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the relative_vigor_index indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["relative_vigor_index"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
