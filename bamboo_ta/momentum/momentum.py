"""Bamboo TA calculations for momentum."""

# -*- coding: utf-8 -*-
# momentum.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def momentum(
    close: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Momentum."""
    # Validate inputs
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None  # Insufficient data

    # Calculate Momentum: difference between current price and price n periods ago
    result = close.diff(length)

    name = f"MOM_{length}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


momentum.__doc__ = """
Name:
    Momentum

Description:
    The Momentum indicator measures the amount that a security's price has changed over
        a given time period. It simply shows the difference between the current price and
        the price "n" periods ago.
        It is one of the simplest momentum indicators to use and understand. The momentum
        indicator can be used as a trend-following oscillator similar to the Moving Average
        Convergence Divergence (MACD). When used this way, buy signals are generated when
        the indicator crosses above zero, and sell signals when it crosses below zero.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.momentum. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 10 leading missing rows.

Interpretation:
    Track changes in MOM_10 between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``MOM_10``.

Column meaning + practical usage:
    MOM_10:
        Track changes in MOM_10 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['MOM_10'] = bta.momentum(df['close'])

    # Method 2: Named result and custom column
    result = bta.momentum(df['close'])
    df['custom_momentum'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.momentum(df['close']).rename('momentum_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.momentum()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'MOM_10']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("momentum", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/m/momentum.asp
"""


def test():
    """
    Test function for the momentum indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the momentum indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["momentum"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
