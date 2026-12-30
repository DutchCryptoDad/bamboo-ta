"""Bamboo TA calculations for average true range."""

# -*- coding: utf-8 -*-
# average_true_range.py

import pandas as pd
from bamboo_ta._wilder import seeded_rma
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def average_true_range(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
    *,
    tradingview: bool = False,
) -> pd.Series:
    """Average True Range (ATR)."""
    min_period = max(length, 2)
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
    true_range = ranges.max(axis=1)
    if tradingview:
        atr = seeded_rma(true_range, length)
    else:
        atr = true_range.rolling(window=length, min_periods=1).mean()

    name = "atr"
    if prefix:
        name = f"{prefix}_{name}"
    atr.name = name

    fill_value = resolve_fillna(fillna)
    atr = apply_offset_and_fill(atr, offset=offset, fillna=fill_value)
    return atr


average_true_range.__doc__ = """
Name:
    Average True Range (ATR)

Description:
    The Average True Range (ATR), smoothed by the Moving Average, is a measure of volatility.
        It was introduced by Welles Wilder in his book 'New Concepts in Technical Trading Systems'.
        ATR is a volatility indicator that measures market volatility by decomposing the entire
        range of an asset price for a specific period.

        https://www.investopedia.com/terms/a/atr.asp

Sources:
    Bamboo TA implementation in bamboo_ta.volatility.average_true_range. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(length, 2)
    prev_close = close.shift()
    ranges = pd.concat([high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1)
    true_range = ranges.max(axis=1)
    atr = seeded_rma(true_range, length)
    atr = true_range.rolling(window=length, min_periods=1).mean()
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in atr between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - tradingview (bool): Use Wilder smoothing seeded by the first full mean of true range. Default is False (partial rolling mean).
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``atr``.

Column meaning + practical usage:
    atr:
        Average true range in price units. Use it as a volatility scale.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['atr'] = bta.average_true_range(df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.average_true_range(df['high'], df['low'], df['close'])
    df['custom_average_true_range'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.average_true_range(df['high'], df['low'], df['close']).rename('average_true_range_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'atr']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.average_true_range()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("average_true_range", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/a/atr.asp
"""


def test():
    """
    Test function for the average_true_range indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the average_true_range indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["average_true_range"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
