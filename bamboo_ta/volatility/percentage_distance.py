"""Bamboo TA calculations for percentage distance."""

# -*- coding: utf-8 -*-
# percentage_distance.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def percentage_distance(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    drift: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Percentage Distance."""
    min_period = max(drift + 1, 2)
    open_ = verify_series(open_, min_period)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if open_ is None or high is None or low is None or close is None:
        return None

    high_low_range = (high - low).clip(lower=0.0001)
    open_close_range = (open_ - close).abs()
    open_close_shifted_range = (open_ - close.shift(drift)).abs()

    pdist = 2 * high_low_range + open_close_shifted_range - open_close_range

    name = "pdist"
    if prefix:
        name = f"{prefix}_{name}"
    pdist.name = name

    fill_value = resolve_fillna(fillna)
    pdist = apply_offset_and_fill(pdist, offset=offset, fillna=fill_value)
    return pdist


percentage_distance.__doc__ = """
Name:
    Percentage Distance

Description:
    Computes a price-distance measure from twice the high-low range, the
    distance between the current open and a lagged close, and the current
    open-close body. Despite the historical name, the result is expressed in
    price units rather than as a percentage.

Sources:
    Bamboo TA implementation in bamboo_ta.volatility.percentage_distance. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(drift + 1, 2)
    high_low_range = (high - low).clip(lower=0.0001)
    open_close_range = (open_ - close).abs()
    open_close_shifted_range = (open_ - close.shift(drift)).abs()
    pdist = 2 * high_low_range + open_close_shifted_range - open_close_range
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 1 leading missing rows.

Interpretation:
    Track changes in pdist between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - open_ (pd.Series): Opening prices.
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - close (pd.Series): Closing prices.
    - drift (int): Lag used for the prior close. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive.
    - prefix (str): Optional prefix for the output name.

Returns:
    pd.Series: Distance values named ``pdist`` (or ``{prefix}_pdist``).

Column meaning + practical usage:
    pdist:
        Range-based distance in price units. The opening gap increases the distance.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df['pdist'] = bta.percentage_distance(
        df['open'], df['high'], df['low'], df['close'], drift=1
    )

    # Method 2: Named result and custom column
    result = bta.percentage_distance(
        df['open'], df['high'], df['low'], df['close'], drift=1
    )
    df['custom_percentage_distance'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.percentage_distance(
        df['open'], df['high'], df['low'], df['close'], drift=1
    ).rename('percentage_distance_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.percentage_distance()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'pdist']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("percentage_distance", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.prorealcode.com/prorealtime-indicators/pricedistance/
"""


def test():
    """
    Test function for the percentage_distance indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the percentage_distance indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["percentage_distance"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
