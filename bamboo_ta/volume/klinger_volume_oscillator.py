"""Bamboo TA calculations for klinger volume oscillator."""

# -*- coding: utf-8 -*-
# klinger_volume_oscillator.py (refactored)

import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def klinger_volume_oscillator(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    fast_length: int = 34,
    slow_length: int = 55,
    signal_length: int = 13,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Klinger Volume Oscillator."""
    min_period = max(slow_length, signal_length) + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if any(series is None for series in (high, low, close, volume)):
        return None

    original_index = close.index
    high = high.reset_index(drop=True)
    low = low.reset_index(drop=True)
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)

    fast_length = int(fast_length) if fast_length > 0 else 34
    slow_length = int(slow_length) if slow_length > 0 else 55
    signal_length = int(signal_length) if signal_length > 0 else 13

    hlc3 = (high + low + close) / 3
    trend = np.where(hlc3.diff() > 0, 1, -1)
    signed_volume = volume * trend

    fast_ema = (
        pd.Series(signed_volume, index=close.index).ewm(span=fast_length, adjust=False).mean()
    )
    slow_ema = (
        pd.Series(signed_volume, index=close.index).ewm(span=slow_length, adjust=False).mean()
    )
    kvo = fast_ema - slow_ema
    kvo_signal = kvo.ewm(span=signal_length, adjust=False).mean()
    kvo_hist = kvo - kvo_signal

    columns = {
        "kvo": kvo,
        "kvo_signal": kvo_signal,
        "kvo_hist": kvo_hist,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )
    result.index = original_index

    return result


klinger_volume_oscillator.__doc__ = """
Name:
    Klinger Volume Oscillator

Description:
    Klinger Volume Oscillator (KVO)

Sources:
    Bamboo TA implementation in bamboo_ta.volume.klinger_volume_oscillator. See Description
    and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(slow_length, signal_length) + 1
    high = high.reset_index(drop=True)
    low = low.reset_index(drop=True)
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)
    fast_length = int(fast_length) if fast_length > 0 else 34
    slow_length = int(slow_length) if slow_length > 0 else 55
    signal_length = int(signal_length) if signal_length > 0 else 13

Availability:
    Leading missing rows on the default reference input: 0
    (kvo, kvo_signal, kvo_hist).

Interpretation:
    Read kvo alongside kvo_signal on the same row. The individual fields are described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - fast_length (int): FAST window in bars. Default is 34.
    - slow_length (int): SLOW window in bars. Default is 55.
    - signal_length (int): SIGNAL window in bars. Default is 13.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``kvo``, ``kvo_signal``, ``kvo_hist``.

Column meaning + practical usage:
    kvo:
        Calculation in local variables: fast_ema - slow_ema
    kvo_signal:
        Calculation in local variables: kvo.ewm(span=signal_length, adjust=False).mean()
    kvo_hist:
        Calculation in local variables: kvo - kvo_signal

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.klinger_volume_oscillator(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Access an individual output
    result = bta.klinger_volume_oscillator(df['high'], df['low'], df['close'], df['volume'])
    primary = result['kvo']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

    # Method 3: Call through the pandas accessor
    result = df.bta.klinger_volume_oscillator()

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("klinger_volume_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the klinger_volume_oscillator indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the klinger_volume_oscillator indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["klinger_volume_oscillator"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
