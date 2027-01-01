"""Bamboo TA calculations for keltner channel."""

# -*- coding: utf-8 -*-
# keltner_channel.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def keltner_channel(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    ema_length: int = 20,
    atr_length: int = 10,
    atr_mult: float = 2.0,
    source: pd.Series | None = None,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Keltner Channel."""
    min_period = max(ema_length, atr_length)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    price = verify_series(source, min_period) if source is not None else close
    offset = get_offset(offset)

    if high is None or low is None or close is None or price is None:
        return None

    prev_close = close.shift()
    true_range = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr = true_range.rolling(window=atr_length, min_periods=1).mean()

    middle = price.ewm(span=ema_length, adjust=False).mean()
    upper = middle + atr_mult * atr
    lower = middle - atr_mult * atr
    width = (upper - lower) / middle.replace(0, np.nan)

    columns = {
        "kc_middle": middle,
        "kc_upper": upper,
        "kc_lower": lower,
        "kc_width": width,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(pd.DataFrame(columns), offset=offset, fillna=fillna)
    return result


keltner_channel.__doc__ = """
Name:
    Keltner Channel

Description:
    The Keltner Channel is a volatility-based indicator that consists of three lines:
        a middle line (typically an EMA), an upper band, and a lower band. The upper and
        lower bands are calculated by adding and subtracting a multiple of the Average
        True Range (ATR) from the middle line.
        Unlike Bollinger Bands which use standard deviation, Keltner Channels use ATR,
        making them more responsive to volatility changes based on trading ranges
        rather than closing prices.

        https://www.investopedia.com/terms/k/keltnerchannel.asp

Sources:
    Bamboo TA implementation in bamboo_ta.volatility.keltner_channel. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(ema_length, atr_length)
    prev_close = close.shift()
    true_range = pd.concat([high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1).max(axis=1)
    atr = true_range.rolling(window=atr_length, min_periods=1).mean()
    middle = price.ewm(span=ema_length, adjust=False).mean()
    upper = middle + atr_mult * atr
    lower = middle - atr_mult * atr
    width = (upper - lower) / middle.replace(0, np.nan)

Availability:
    Leading missing rows on the default reference input: 0
    (kc_middle, kc_upper, kc_lower, kc_width).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - ema_length (int): EMA window in bars. Default is 20.
    - atr_length (int): Window for average true range in bars. Default is 10.
    - atr_mult (float): Used in atr_mult * atr. Default is 2.0.
    - source (pandas.Series | None): Input source or source selector. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``kc_middle``, ``kc_upper``, ``kc_lower``, ``kc_width``.

Column meaning + practical usage:
    kc_middle:
        Central reference line for measuring displacement within the channel.
    kc_upper:
        Upper boundary. Compare the input with this level to identify excursions above the band.
    kc_lower:
        Lower boundary. Compare the input with this level to identify excursions below the band.
    kc_width:
        Band separation. Compare successive values to track expansion and contraction.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['kc_middle', 'kc_upper', 'kc_lower', 'kc_width']
    df[columns] = bta.keltner_channel(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.keltner_channel(df['high'], df['low'], df['close'])
    df['custom_kc_middle'] = result['kc_middle']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.keltner_channel(df['high'], df['low'], df['close']).add_prefix('keltner_channel_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'kc_upper', 'kc_lower']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.keltner_channel()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("keltner_channel", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/k/keltnerchannel.asp
"""


def test():
    """
    Test function for the keltner_channel indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the keltner_channel indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["keltner_channel"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
