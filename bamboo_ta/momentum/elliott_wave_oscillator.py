"""Bamboo TA calculations for elliott wave oscillator."""

# -*- coding: utf-8 -*-
# elliott_wave_oscillator.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_sma,
    apply_offset_and_fill,
    resolve_fillna,
)


def elliott_wave_oscillator(
    close: pd.Series,
    sma1_period: int = 5,
    sma2_period: int = 35,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Elliott Wave Oscillator."""
    # Validate inputs (use longer period for validation)
    min_period = max(sma1_period, sma2_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return  # Insufficient data

    # Calculate SMAs using shared utility
    sma1 = calculate_sma(close, sma1_period)
    sma2 = calculate_sma(close, sma2_period)

    # Calculate EWO: percentage difference normalized by close price
    result = ((sma1 - sma2) / close) * 100

    # Name result with parameters
    name = f"EWO_{sma1_period}_{sma2_period}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


elliott_wave_oscillator.__doc__ = """
Name:
    Elliott Wave Oscillator

Description:
    The Elliott Wave Oscillator (EWO) is a tool to help identify the trend and
        overall market pattern, assisting in finding future trading opportunities.
        It is derived by calculating the difference between a short and long period
        simple moving average, then normalizing the result with the close price.

Formula:
    The EWO helps identify Elliott Wave patterns by showing momentum changes
        between short and long term trends. Positive values indicate upward momentum,
        negative values indicate downward momentum.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.elliott_wave_oscillator. See Description
    and More info for background and references.

Availability:
    Default reference input, before filling or shifting: 34 leading missing rows.

Interpretation:
    Track changes in EWO_5_35 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - sma1_period (int): SMA1 window in bars. Default is 5.
    - sma2_period (int): SMA2 window in bars. Default is 35.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``EWO_5_35``.

Column meaning + practical usage:
    EWO_5_35:
        Track changes in EWO_5_35 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['EWO_5_35'] = bta.elliott_wave_oscillator(df['close'])

    # Method 2: Named result and custom column
    result = bta.elliott_wave_oscillator(df['close'])
    df['custom_elliott_wave_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.elliott_wave_oscillator(df['close']).rename('elliott_wave_oscillator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.elliott_wave_oscillator()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'EWO_5_35']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("elliott_wave_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/e/elliottwavetheory.asp
"""


def test():
    """
    Test function for the elliott_wave_oscillator indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the elliott_wave_oscillator indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["elliott_wave_oscillator"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
