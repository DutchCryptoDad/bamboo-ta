"""Bamboo TA calculations for absolute price oscillator."""

# -*- coding: utf-8 -*-
# absolute_price_oscillator.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_sma,
    calculate_ema,
    apply_offset_and_fill,
    resolve_fillna,
)


def absolute_price_oscillator(
    close: pd.Series,
    fast: int = 12,
    slow: int = 26,
    mamode: str = "sma",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Absolute Price Oscillator (APO)."""
    # Validate inputs (use slow as minimum period)
    min_period = max(fast, slow)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    # Ensure fast < slow
    if fast > slow:
        fast, slow = slow, fast

    # Calculate moving averages based on mode using shared utilities
    mamode_lower = mamode.lower()
    if mamode_lower == "sma":
        fast_ma = calculate_sma(close, fast)
        slow_ma = calculate_sma(close, slow)
    elif mamode_lower == "ema":
        fast_ma = calculate_ema(close, span=fast)
        slow_ma = calculate_ema(close, span=slow)
    else:
        raise ValueError("mamode must be either 'sma' or 'ema'")

    # Calculate APO (difference between fast and slow MA)
    result = fast_ma - slow_ma

    # Name result with parameters
    name = f"APO_{fast}_{slow}_{mamode.upper()}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


absolute_price_oscillator.__doc__ = """
Name:
    Absolute Price Oscillator (APO)

Description:
    The Absolute Price Oscillator (APO) is a momentum indicator that measures
            the difference between two moving averages. It's similar to the MACD
            (Moving Average Convergence Divergence) but displays the difference in
            absolute terms rather than percentage terms.

Formula:
    APO = Fast MA - Slow MA
            The APO helps identify:
            - Trend direction: Positive values indicate uptrend, negative indicate downtrend
            - Momentum strength: Larger absolute values indicate stronger momentum
            - Potential reversals: Crosses above/below zero signal trend changes
            Supports both SMA and EMA modes for moving average calculation.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.absolute_price_oscillator. See Description
    and More info for background and references.

Availability:
    Default reference input, before filling or shifting: 25 leading missing rows.

Interpretation:
    Track changes in APO_12_26_SMA between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - fast (int): Fast window in bars. Default is 12.
    - slow (int): Slow window in bars. Default is 26.
    - mamode (str): Moving average method used for smoothing. Default is 'sma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``APO_12_26_SMA``.

Column meaning + practical usage:
    APO_12_26_SMA:
        Track changes in APO_12_26_SMA between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['APO_12_26_SMA'] = bta.absolute_price_oscillator(df['close'])

    # Method 2: Named result and custom column
    result = bta.absolute_price_oscillator(df['close'])
    df['custom_absolute_price_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.absolute_price_oscillator(df['close']).rename('absolute_price_oscillator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.absolute_price_oscillator()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'APO_12_26_SMA']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("absolute_price_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.tradingtechnologies.com/xtrader-help/x-study/technical-indicator-definitions/absolute-price-oscillator-apo/
"""


def test():
    """
    Test function for the absolute_price_oscillator indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the absolute_price_oscillator indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["absolute_price_oscillator"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
