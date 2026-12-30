"""Bamboo TA calculations for chande kroll stop."""

# -*- coding: utf-8 -*-
# chande_kroll_stop.py

import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def chande_kroll_stop(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    atr_length: int = 10,
    atr_scalar: float = 1.0,
    stop_length: int = 9,
    trading_view_mode: bool = True,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Chande Kroll Stop."""
    atr_length = int(atr_length) if atr_length > 0 else 10
    default_scalar = 1.0 if trading_view_mode else 3.0
    atr_scalar = float(atr_scalar) if atr_scalar > 0 else default_scalar
    stop_length = int(stop_length) if stop_length > 0 else (9 if trading_view_mode else 20)
    min_period = max(atr_length, stop_length)

    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if any(series is None for series in (high, low, close)):
        return None

    high = high.copy()
    low = low.copy()
    close = close.copy()

    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

    if trading_view_mode:
        atr = true_range.ewm(alpha=1 / atr_length, adjust=False).mean()
    else:
        atr = true_range.rolling(window=atr_length).mean()

    long_stop_initial = high.rolling(window=atr_length).max() - atr_scalar * atr
    short_stop_initial = low.rolling(window=atr_length).min() + atr_scalar * atr

    long_stop = long_stop_initial.rolling(window=stop_length).max()
    short_stop = short_stop_initial.rolling(window=stop_length).min()

    columns = {
        "long_stop": long_stop,
        "short_stop": short_stop,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )
    return result


chande_kroll_stop.__doc__ = """
Name:
    Chande Kroll Stop

Description:
    Chande Kroll Stop (CKSP).

Sources:
    Bamboo TA implementation in bamboo_ta.trend.chande_kroll_stop. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    atr_length = int(atr_length) if atr_length > 0 else 10
    atr_scalar = float(atr_scalar) if atr_scalar > 0 else default_scalar
    stop_length = int(stop_length) if stop_length > 0 else 9 if trading_view_mode else 20
    min_period = max(atr_length, stop_length)
    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

Availability:
    Leading missing rows on the default reference input: 17
    (long_stop, short_stop).

Interpretation:
    Read long_stop alongside short_stop on the same row. The individual fields are described
    below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - atr_length (int): Window for average true range in bars. Default is 10.
    - atr_scalar (float): Used in atr_scalar > 0. Default is 1.0.
    - stop_length (int): STOP window in bars. Default is 9.
    - trading_view_mode (bool): Enable the trading view mode option when true. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``long_stop``, ``short_stop``.

Column meaning + practical usage:
    long_stop:
        Stop level in price units. Check which side of the position it applies to.
    short_stop:
        Stop level in price units. Check which side of the position it applies to.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['long_stop', 'short_stop']
    df[columns] = bta.chande_kroll_stop(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.chande_kroll_stop(df['high'], df['low'], df['close'])
    df['custom_long_stop'] = result['long_stop']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.chande_kroll_stop(df['high'], df['low'], df['close']).add_prefix('chande_kroll_stop_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'long_stop']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.chande_kroll_stop()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("chande_kroll_stop", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the chande_kroll_stop indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the chande_kroll_stop indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["chande_kroll_stop"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
