"""Bamboo TA calculations for mass index."""

# -*- coding: utf-8 -*-
# mass_index.py

import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def mass_index(
    high: pd.Series,
    low: pd.Series,
    fast_length: int = 9,
    slow_length: int = 25,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Mass Index."""
    if slow_length < fast_length:
        fast_length, slow_length = slow_length, fast_length

    min_period = max(fast_length, slow_length)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    offset = get_offset(offset)

    if high is None or low is None:
        return None

    high_low_range = high - low
    ema1 = high_low_range.ewm(span=fast_length, adjust=False).mean()
    ema2 = ema1.ewm(span=fast_length, adjust=False).mean()
    ratio = ema1 / ema2
    mass = ratio.rolling(window=slow_length, min_periods=slow_length).sum()

    name = "mass_index"
    if prefix:
        name = f"{prefix}_{name}"
    mass.name = name

    fill_value = resolve_fillna(fillna)
    mass = apply_offset_and_fill(mass, offset=offset, fillna=fill_value)
    return mass


mass_index.__doc__ = """
Name:
    Mass Index

Description:
    Mass Index (MASSI)

Sources:
    Bamboo TA implementation in bamboo_ta.volatility.mass_index. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(fast_length, slow_length)
    high_low_range = high - low
    ema1 = high_low_range.ewm(span=fast_length, adjust=False).mean()
    ema2 = ema1.ewm(span=fast_length, adjust=False).mean()
    ratio = ema1 / ema2
    mass = ratio.rolling(window=slow_length, min_periods=slow_length).sum()
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 24 leading missing rows.

Interpretation:
    Track changes in mass_index between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - fast_length (int): FAST window in bars. Default is 9.
    - slow_length (int): SLOW window in bars. Default is 25.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``mass_index``.

Column meaning + practical usage:
    mass_index:
        Track changes in mass_index between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['mass_index'] = bta.mass_index(df['high'], df['low'])

    # Method 2: Named result and custom column
    result = bta.mass_index(df['high'], df['low'])
    df['custom_mass_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.mass_index(df['high'], df['low']).rename('mass_index_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.mass_index()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'mass_index']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("mass_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the mass_index indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the mass_index indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["mass_index"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
