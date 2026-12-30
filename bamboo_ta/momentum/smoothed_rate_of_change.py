"""Bamboo TA calculations for smoothed rate of change."""

# -*- coding: utf-8 -*-
# smoothed_rate_of_change.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_ema,
    apply_offset_and_fill,
    resolve_fillna,
)


def smoothed_rate_of_change(
    close: pd.Series,
    roclen: int = 21,
    emalen: int = 13,
    smooth: int = 21,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Smoothed Rate of Change (SROC)."""
    # Validate inputs (use max of all periods)
    min_period = max(roclen, emalen, smooth)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return  # Insufficient data

    # Calculate EMA of the close price using shared utility
    ema = calculate_ema(close, span=emalen)

    sroc = ema.diff(smooth) / ema.shift(smooth) * 100

    name = f"SROC_{roclen}_{emalen}_{smooth}"
    if prefix:
        name = f"{prefix}_{name}"
    sroc.name = name

    fill_value = resolve_fillna(fillna)
    sroc = apply_offset_and_fill(sroc, offset=offset, fillna=fill_value)
    return sroc


smoothed_rate_of_change.__doc__ = """
Name:
    Smoothed Rate of Change (SROC)

Description:
    The Smoothed Rate of Change (SROC) is a momentum oscillator that applies
        an exponential moving average (EMA) to price data first, then calculates
        the rate of change on the smoothed values. This reduces noise and provides
        a clearer view of momentum trends.

Formula:
    1. EMA = EMA(close, emalen)
        2. SROC = ((EMA - EMA[smooth]) / EMA[smooth]) * 100
        The indicator helps identify momentum shifts while filtering out short-term
        price fluctuations that can create false signals.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.smoothed_rate_of_change. See Description
    and More info for background and references.

Availability:
    Default reference input, before filling or shifting: 21 leading missing rows.

Interpretation:
    Track changes in SROC_21_13_21 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - roclen (int): Used in max(roclen, emalen, smooth). Default is 21.
    - emalen (int): Used in max(roclen, emalen, smooth). Default is 13.
    - smooth (int): Used in ema.diff(smooth). Default is 21.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``SROC_21_13_21``.

Column meaning + practical usage:
    SROC_21_13_21:
        Track changes in SROC_21_13_21 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['SROC_21_13_21'] = bta.smoothed_rate_of_change(df['close'])

    # Method 2: Named result and custom column
    result = bta.smoothed_rate_of_change(df['close'])
    df['custom_smoothed_rate_of_change'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.smoothed_rate_of_change(df['close']).rename('smoothed_rate_of_change_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.smoothed_rate_of_change()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'SROC_21_13_21']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("smoothed_rate_of_change", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.tradingview.com/script/jFQn4jYZ-WaveTrend-with-Crosses-LazyBear/
"""


def test():
    """
    Test function for the smoothed_rate_of_change indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the smoothed_rate_of_change indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["smoothed_rate_of_change"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
