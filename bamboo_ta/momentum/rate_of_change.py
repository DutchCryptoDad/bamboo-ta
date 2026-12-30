"""Bamboo TA calculations for rate of change."""

# -*- coding: utf-8 -*-
# rate_of_change.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def rate_of_change(
    close: pd.Series,
    period: int = 21,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Rate of Change (ROC)."""
    # Validate inputs
    close = verify_series(close, period)
    offset = get_offset(offset)

    if close is None:
        return None  # Insufficient data

    # Calculate Rate of Change: percentage change over period
    # ROC = ((close - close_shifted) / close_shifted) * 100
    result = close.diff(period) / close.shift(period) * 100

    name = f"ROC_{period}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


rate_of_change.__doc__ = """
Name:
    Rate of Change (ROC)

Description:
    The Rate of Change (ROC) is a momentum oscillator that measures the percentage
            change in price between the current price and the price n periods ago.

Formula:
    ROC is used to identify the speed at which prices are changing. Positive values
            indicate upward momentum, while negative values indicate downward momentum.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.rate_of_change. See Description and More
    info for background and references.

Availability:
    Default reference input, before filling or shifting: 21 leading missing rows.

Interpretation:
    Track changes in ROC_21 between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 21.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``ROC_21``.

Column meaning + practical usage:
    ROC_21:
        Track changes in ROC_21 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['ROC_21'] = bta.rate_of_change(df['close'])

    # Method 2: Named result and custom column
    result = bta.rate_of_change(df['close'])
    df['custom_rate_of_change'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.rate_of_change(df['close']).rename('rate_of_change_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.rate_of_change()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'ROC_21']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rate_of_change", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/r/rateofchange.asp
"""


def test():
    """
    Test function for the rate_of_change indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the rate_of_change indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["rate_of_change"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
