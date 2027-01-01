"""Bamboo TA calculations for bias ratio arbiter ratio."""

# -*- coding: utf-8 -*-
# brar.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta.utils import verify_series, get_offset, finalize_dataframe


def bias_ratio_arbiter_ratio(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 26,
    scalar: float = 100,
    drift: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """BR and AR Indicator."""
    # Validate inputs
    min_period = length + drift
    open_ = verify_series(open_, min_period)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if open_ is None or high is None or low is None or close is None:
        return None

    # Calculate ranges for AR
    high_open_range = high - open_
    open_low_range = open_ - low

    # Calculate sums for AR
    ar_numerator = high_open_range.rolling(window=length).sum()
    ar_denominator = open_low_range.rolling(window=length).sum()

    # Avoid division by zero for AR
    ar_denominator = ar_denominator.replace(0, np.nan)

    # Calculate AR
    ar = scalar * ar_numerator / ar_denominator

    # Calculate ranges for BR (using previous close)
    previous_close = close.shift(drift)
    hcy = high - previous_close  # High minus yesterday's close
    cyl = previous_close - low  # Yesterday's close minus low

    # Zero out negative values (only positive pressure counts)
    hcy = hcy.where(hcy > 0, 0)
    cyl = cyl.where(cyl > 0, 0)

    # Calculate sums for BR
    br_numerator = hcy.rolling(window=length).sum()
    br_denominator = cyl.rolling(window=length).sum()

    # Avoid division by zero for BR
    br_denominator = br_denominator.replace(0, np.nan)

    # Calculate BR
    br = scalar * br_numerator / br_denominator

    # Create result DataFrame with parameter-inclusive names
    columns = {f"AR_{length}": ar, f"BR_{length}": br}

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


bias_ratio_arbiter_ratio.__doc__ = """
Name:
    BR and AR Indicator

Description:
    Measures buying and selling pressure with two rolling ratios. AR compares
        high-to-open pressure with open-to-low pressure. BR compares positive
        high-to-prior-close pressure with positive prior-close-to-low pressure.
        A value near ``scalar`` means numerator and denominator pressure are similar.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.bias_ratio_arbiter_ratio. See Description
    and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = length + drift
    high_open_range = high - open_
    open_low_range = open_ - low
    ar_numerator = high_open_range.rolling(window=length).sum()
    ar_denominator = open_low_range.rolling(window=length).sum()
    ar_denominator = ar_denominator.replace(0, np.nan)
    ar = scalar * ar_numerator / ar_denominator
    previous_close = close.shift(drift)

Availability:
    Leading missing rows on the default reference input: 25
    (AR_26, BR_26).

Interpretation:
    Read AR_26 alongside BR_26 on the same row. The individual fields are described below.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 26.
    - scalar (float): Scale factor applied to the calculation. Default is 100.
    - drift (int): Distance in bars used for lagged comparisons. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``AR_26``, ``BR_26``.

Column meaning + practical usage:
    AR_26:
        AR (BR and AR Indicator). Access this field with result['AR_26'].
    BR_26:
        BR (BR and AR Indicator). Access this field with result['BR_26'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['AR_26', 'BR_26']
    df[columns] = bta.bias_ratio_arbiter_ratio(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.bias_ratio_arbiter_ratio(df['open'], df['high'], df['low'], df['close'])
    df['custom_AR_26'] = result['AR_26']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.bias_ratio_arbiter_ratio(df['open'], df['high'], df['low'], df['close']).add_prefix('bias_ratio_arbiter_ratio_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.bias_ratio_arbiter_ratio()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'AR_26']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("bias_ratio_arbiter_ratio", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    BR/AR is commonly used in Asian technical analysis; formulas are documented in this module.
"""


def test():
    """Exercise the exported function and propagate calculation failures."""
    from bamboo_ta import test_indicator

    return test_indicator(bias_ratio_arbiter_ratio)


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
