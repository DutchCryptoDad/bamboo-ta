"""Bamboo TA calculations for thermometer."""

# -*- coding: utf-8 -*-
# thermometer.py

import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def thermometer(
    high: pd.Series,
    low: pd.Series,
    length: int = 20,
    long_factor: float = 2.0,
    short_factor: float = 0.5,
    drift: int = 1,
    as_int: bool = True,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Thermometer."""
    min_period = max(length, drift + 1)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    offset = get_offset(offset)

    if high is None or low is None:
        return None

    thermo_low = (low.shift(drift) - low).abs()
    thermo_high = (high - high.shift(drift)).abs()
    thermo = thermo_low.where(~(thermo_high > thermo_low), thermo_high)
    thermo_ma = thermo.ewm(span=length, adjust=False).mean()

    thermo_long = thermo < (thermo_ma * long_factor)
    thermo_short = thermo > (thermo_ma * short_factor)

    if as_int:
        thermo_long = thermo_long.astype(int)
        thermo_short = thermo_short.astype(int)

    result = pd.DataFrame(
        {
            "thermo": thermo,
            "thermo_ma": thermo_ma,
            "thermo_long": thermo_long,
            "thermo_short": thermo_short,
        }
    )

    if prefix:
        result.columns = [f"{prefix}_{col}" for col in result.columns]

    return finalize_dataframe(result, offset=offset, fillna=fillna)


thermometer.__doc__ = """
Name:
    Thermometer

Description:
    Elders Thermometer (THERMO)

Sources:
    Bamboo TA implementation in bamboo_ta.volatility.thermometer. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(length, drift + 1)
    thermo_low = (low.shift(drift) - low).abs()
    thermo_high = (high - high.shift(drift)).abs()
    thermo = thermo_low.where(~(thermo_high > thermo_low), thermo_high)
    thermo_ma = thermo.ewm(span=length, adjust=False).mean()
    thermo_long = thermo < thermo_ma * long_factor
    thermo_short = thermo > thermo_ma * short_factor

Availability:
    Leading missing rows on the default reference input: 1
    (thermo, thermo_ma); 0 (thermo_long, thermo_short).

Interpretation:
    Read thermo alongside thermo_ma on the same row. The individual fields are described
    below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - length (int): Primary lookback length. Default is 20.
    - long_factor (float): Used in thermo_ma * long_factor. Default is 2.0.
    - short_factor (float): Used in thermo_ma * short_factor. Default is 0.5.
    - drift (int): Distance in bars used for lagged comparisons. Default is 1.
    - as_int (bool): Return integer flags for conditions. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``thermo``, ``thermo_ma``, ``thermo_long``, ``thermo_short``.

Column meaning + practical usage:
    thermo:
        Calculation in local variables: thermo_low.where(~(thermo_high > thermo_low), thermo_high)
    thermo_ma:
        Calculation in local variables: thermo.ewm(span=length, adjust=False).mean()
    thermo_long:
        thermo long (Thermometer). Access this field with result['thermo_long'].
    thermo_short:
        thermo short (Thermometer). Access this field with result['thermo_short'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['thermo', 'thermo_ma', 'thermo_long', 'thermo_short']
    df[columns] = bta.thermometer(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.thermometer(df['high'], df['low'])
    df['custom_thermo'] = result['thermo']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.thermometer(df['high'], df['low']).add_prefix('thermometer_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.thermometer()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'thermo']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("thermometer", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the thermometer indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the thermometer indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["thermometer"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
