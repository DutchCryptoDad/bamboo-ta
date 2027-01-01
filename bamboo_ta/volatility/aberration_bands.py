"""Bamboo TA calculations for aberration bands."""

# -*- coding: utf-8 -*-
# aberration_bands.py

import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_sma,
    calculate_atr,
    finalize_dataframe,
)


def aberration_bands(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 5,
    atr_length: int = 15,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Aberration Bands."""
    min_period = max(length, atr_length)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    typical_price = (high + low + close) / 3.0
    middle = calculate_sma(typical_price, length)
    atr = calculate_atr(high, low, close, length=atr_length)

    columns = {
        "aber_middle": middle,
        "aber_upper": middle + atr,
        "aber_lower": middle - atr,
        "aber_atr": atr,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(pd.DataFrame(columns), offset=offset, fillna=fillna)
    return result


aberration_bands.__doc__ = """
Name:
    Aberration Bands

Description:
    Aberration Bands (ABER)

Sources:
    Bamboo TA implementation in bamboo_ta.volatility.aberration_bands. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(length, atr_length)
    typical_price = (high + low + close) / 3.0
    middle = calculate_sma(typical_price, length)
    atr = calculate_atr(high, low, close, length=atr_length)

Availability:
    Leading missing rows on the default reference input: 4
    (aber_middle); 14 (aber_upper, aber_lower, aber_atr).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 5.
    - atr_length (int): Window for average true range in bars. Default is 15.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``aber_middle``, ``aber_upper``, ``aber_lower``, ``aber_atr``.

Column meaning + practical usage:
    aber_middle:
        Central reference line for measuring displacement within the channel.
    aber_upper:
        Upper boundary. Compare the input with this level to identify excursions above the band.
    aber_lower:
        Lower boundary. Compare the input with this level to identify excursions below the band.
    aber_atr:
        Average true range in price units. Use it as a volatility scale.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['aber_middle', 'aber_upper', 'aber_lower', 'aber_atr']
    df[columns] = bta.aberration_bands(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.aberration_bands(df['high'], df['low'], df['close'])
    df['custom_aber_middle'] = result['aber_middle']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.aberration_bands(df['high'], df['low'], df['close']).add_prefix('aberration_bands_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'aber_upper', 'aber_lower']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.aberration_bands()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("aberration_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the aberration_bands indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the aberration_bands indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["aberration_bands"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
