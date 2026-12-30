"""Bamboo TA calculations for true range."""

# -*- coding: utf-8 -*-
# true_range.py

import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def true_range(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """True Range (TR)."""
    min_period = 2
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    prev_close = close.shift()
    ranges = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    )
    tr = ranges.max(axis=1)

    name = "true_range"
    if prefix:
        name = f"{prefix}_{name}"
    tr.name = name

    fill_value = resolve_fillna(fillna)
    tr = apply_offset_and_fill(tr, offset=offset, fillna=fill_value)
    return tr


true_range.__doc__ = """
Name:
    True Range (TR)

Description:
    The True Range indicator measures market volatility. True Range is defined as the greatest of the following:
        - The current high minus the current low
        - The absolute value of the current high minus the previous close
        - The absolute value of the current low minus the previous close
        This measure accounts for gaps in price movement and provides a more comprehensive
        measure of price volatility than simply looking at the high-low range.

        https://www.investopedia.com/terms/a/atr.asp
        df['low'],
        df['close'],

Sources:
    Bamboo TA implementation in bamboo_ta.volatility.true_range. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    prev_close = close.shift()
    ranges = pd.concat([high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1)
    tr = ranges.max(axis=1)
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in true_range between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``true_range``.

Column meaning + practical usage:
    true_range:
        Track changes in true_range between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['true_range'] = bta.true_range(df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.true_range(df['high'], df['low'], df['close'])
    df['custom_true_range'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.true_range(df['high'], df['low'], df['close']).rename('true_range_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'true_range']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.true_range()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("true_range", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/a/atr.asp
"""


def test():
    """
    Test function for the true_range indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the true_range indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["true_range"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
