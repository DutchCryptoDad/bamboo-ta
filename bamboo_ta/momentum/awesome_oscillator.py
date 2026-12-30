"""Bamboo TA calculations for awesome oscillator."""

# -*- coding: utf-8 -*-
# awesome_oscillator.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_sma,
    apply_offset_and_fill,
    resolve_fillna,
)


def awesome_oscillator(
    high: pd.Series,
    low: pd.Series,
    fast: int = 5,
    slow: int = 34,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Awesome Oscillator (AO)."""
    # Validate inputs (use slow as minimum period)
    min_period = max(fast, slow)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    offset = get_offset(offset)

    if high is None or low is None:
        return None

    # Calculate median price
    median_price = 0.5 * (high + low)

    # Calculate SMAs using shared utility
    sma_fast = calculate_sma(median_price, fast)
    sma_slow = calculate_sma(median_price, slow)

    # Calculate Awesome Oscillator
    result = sma_fast - sma_slow

    # Name result with parameters
    name = f"AO_{fast}_{slow}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)

    return result


awesome_oscillator.__doc__ = """
Name:
    Awesome Oscillator (AO)

Description:
    The Awesome Oscillator is a momentum indicator developed by Bill Williams that
            measures market momentum. It is calculated by subtracting a 34-period simple
            moving average (SMA) of the median price from a 5-period SMA of the median price.
            The median price is the average of the high and low prices: (High + Low) / 2

Formula:
    AO = SMA(Median Price, 5) - SMA(Median Price, 34)
            Interpretation:
            - Positive values: Short-term momentum is higher than long-term (bullish)
            - Negative values: Short-term momentum is lower than long-term (bearish)
            - Crossovers: Zero line crosses signal momentum shifts
            - Twin peaks: Divergence patterns for trend reversals

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.awesome_oscillator. See Description and
    More info for background and references.

Availability:
    Default reference input, before filling or shifting: 33 leading missing rows.

Interpretation:
    Track changes in AO_5_34 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - fast (int): Fast window in bars. Default is 5.
    - slow (int): Slow window in bars. Default is 34.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``AO_5_34``.

Column meaning + practical usage:
    AO_5_34:
        Track changes in AO_5_34 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['AO_5_34'] = bta.awesome_oscillator(df['high'], df['low'])

    # Method 2: Named result and custom column
    result = bta.awesome_oscillator(df['high'], df['low'])
    df['custom_awesome_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.awesome_oscillator(df['high'], df['low']).rename('awesome_oscillator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.awesome_oscillator()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'AO_5_34']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("awesome_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/a/awesomeoscillator.asp
"""


def test():
    """
    Test function for the awesome_oscillator indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the awesome_oscillator indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["awesome_oscillator"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
