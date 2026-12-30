"""Bamboo TA calculations for aroon."""

# -*- coding: utf-8 -*-
# aroon.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def _recent_maximum_index(values) -> float:
    return len(values) - 1 - np.argmax(values)


def _recent_minimum_index(values) -> float:
    return len(values) - 1 - np.argmin(values)


def aroon(
    high: pd.Series,
    low: pd.Series,
    length: int = 14,
    scalar: float = 100,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Aroon."""
    length = max(int(length), 1)
    scalar = float(scalar) if scalar else 100.0
    high = verify_series(high, length)
    low = verify_series(low, length)
    offset = get_offset(offset)

    if high is None or low is None:
        return None

    high_periods = high.rolling(window=length, min_periods=length).apply(
        _recent_maximum_index,
        raw=True,
    )
    low_periods = low.rolling(window=length, min_periods=length).apply(
        _recent_minimum_index,
        raw=True,
    )

    aroon_up = scalar * (1 - (high_periods / length))
    aroon_down = scalar * (1 - (low_periods / length))
    aroon_osc = aroon_up - aroon_down

    columns = {
        "aroon_up": aroon_up,
        "aroon_down": aroon_down,
        "aroon_osc": aroon_osc,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )
    return result


aroon.__doc__ = """
Name:
    Aroon

Description:
    Aroon & Aroon Oscillator (AROON).

Sources:
    Bamboo TA implementation in bamboo_ta.trend.aroon. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    scalar = float(scalar) if scalar else 100.0
    high_periods = high.rolling(window=length, min_periods=length).apply(_recent_maximum_index, raw=True)
    low_periods = low.rolling(window=length, min_periods=length).apply(_recent_minimum_index, raw=True)
    aroon_up = scalar * (1 - high_periods / length)
    aroon_down = scalar * (1 - low_periods / length)
    aroon_osc = aroon_up - aroon_down

Availability:
    Leading missing rows on the default reference input: 13
    (aroon_up, aroon_down, aroon_osc).

Interpretation:
    Read aroon_up alongside aroon_down on the same row. The individual fields are described
    below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - length (int): Primary lookback length. Default is 14.
    - scalar (float): Scale factor applied to the calculation. Default is 100.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``aroon_up``, ``aroon_down``, ``aroon_osc``.

Column meaning + practical usage:
    aroon_up:
        Calculation in local variables: scalar * (1 - high_periods / length)
    aroon_down:
        Calculation in local variables: scalar * (1 - low_periods / length)
    aroon_osc:
        Calculation in local variables: aroon_up - aroon_down

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['aroon_up', 'aroon_down', 'aroon_osc']
    df[columns] = bta.aroon(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.aroon(df['high'], df['low'])
    df['custom_aroon_up'] = result['aroon_up']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.aroon(df['high'], df['low']).add_prefix('aroon_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.aroon()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'aroon_up']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("aroon", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the aroon indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the aroon indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["aroon"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
