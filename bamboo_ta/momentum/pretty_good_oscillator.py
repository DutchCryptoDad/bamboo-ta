"""Bamboo TA calculations for pretty good oscillator."""

# -*- coding: utf-8 -*-
# pretty_good_oscillator.py
import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
    calculate_sma,
)


def pretty_good_oscillator(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Pretty Good Oscillator (PGO)."""
    min_period = length + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    sma_close = calculate_sma(close, length)

    high_low = high - low
    high_close = (high - close.shift(1)).abs()
    low_close = (low - close.shift(1)).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    ema_atr = true_range.ewm(span=length, adjust=False).mean()

    pgo = (close - sma_close) / ema_atr.replace(0, np.nan)

    name = "pgo"
    if prefix:
        name = f"{prefix}_{name}"
    pgo.name = name

    fill_value = resolve_fillna(fillna)
    pgo = apply_offset_and_fill(pgo, offset=offset, fillna=fill_value)
    return pgo


pretty_good_oscillator.__doc__ = """
Name:
    Pretty Good Oscillator (PGO)

Description:
    Measures how far the close is from its SMA in ATR units, highlighting
        potential breakout conditions.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.pretty_good_oscillator. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = length + 1
    sma_close = calculate_sma(close, length)
    high_low = high - low
    high_close = (high - close.shift(1)).abs()
    low_close = (low - close.shift(1)).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    ema_atr = true_range.ewm(span=length, adjust=False).mean()
    pgo = (close - sma_close) / ema_atr.replace(0, np.nan)

Availability:
    Default reference input, before filling or shifting: 13 leading missing rows.

Interpretation:
    Track changes in pgo between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``pgo``.

Column meaning + practical usage:
    pgo:
        Track changes in pgo between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['pgo'] = bta.pretty_good_oscillator(df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.pretty_good_oscillator(df['high'], df['low'], df['close'])
    df['custom_pretty_good_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.pretty_good_oscillator(df['high'], df['low'], df['close']).rename('pretty_good_oscillator_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'pgo']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.pretty_good_oscillator()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("pretty_good_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Run the Pretty Good Oscillator through the shared harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["pretty_good_oscillator"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
