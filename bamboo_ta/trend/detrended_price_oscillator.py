"""Bamboo TA calculations for detrended price oscillator."""

# -*- coding: utf-8 -*-
# detrended_price_oscillator.py

import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)


def detrended_price_oscillator(
    close: pd.Series,
    length: int = 20,
    centered: bool = True,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Detrended Price Oscillator."""
    length = max(int(length), 1)
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    close = close.copy()
    t = int(0.5 * length) + 1
    ma = close.rolling(window=length).mean()

    if centered:
        dpo = (close.shift(t) - ma).shift(-t)
    else:
        dpo = close - ma.shift(t)

    name = "dpo"
    if prefix:
        name = f"{prefix}_{name}"
    dpo.name = name

    fill_value = resolve_fillna(fillna)
    dpo = apply_offset_and_fill(dpo, offset=offset, fillna=fill_value)
    return dpo


detrended_price_oscillator.__doc__ = """
Name:
    Detrended Price Oscillator

Description:
    Detrended Price Oscillator (DPO).

    Centered values are chart coordinates. At row t they subtract the moving
    average ending floor(length / 2) + 1 bars later (11 for length 20).
    For signals use centered=False, which subtracts a past average, or delay
    the centered output by that many bars to preserve its formula. Avoid
    negative offsets and backward filling when simulating live decisions.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.detrended_price_oscillator. See Description
    and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    t = int(0.5 * length) + 1
    ma = close.rolling(window=length).mean()
    dpo = (close.shift(t) - ma).shift(-t)
    dpo = close - ma.shift(t)
    fill_value = resolve_fillna(fillna)

Availability:
    Centered output uses future observations. Use lookahead=False for causal calculations.
    Default reference input, before filling or shifting: 8 leading missing rows.

Interpretation:
    Track changes in dpo between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - centered (bool): Enable the centered option when true. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``dpo``.

Column meaning + practical usage:
    dpo:
        Track changes in dpo between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['dpo'] = bta.detrended_price_oscillator(df['close'], centered=False)

    # Method 2: Named result and custom column
    result = bta.detrended_price_oscillator(df['close'], centered=False)
    df['custom_detrended_price_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.detrended_price_oscillator(df['close'], centered=False).rename('detrended_price_oscillator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.detrended_price_oscillator(centered=False)
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'dpo']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("detrended_price_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the detrended_price_oscillator indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the detrended_price_oscillator indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["detrended_price_oscillator"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
