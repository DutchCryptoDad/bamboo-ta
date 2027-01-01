"""Bamboo TA calculations for average directional index."""

# -*- coding: utf-8 -*-
# average_directional_index.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def average_directional_index(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    signal_length: int | None = None,
    scalar: float = 100,
    drift: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Average Directional Index."""
    length = max(int(length), 1)
    signal_length = int(signal_length) if signal_length and signal_length > 0 else length
    drift = max(int(drift), 1)
    scalar = float(scalar) if scalar else 100.0
    min_period = max(length, signal_length) + drift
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
    atr = true_range.rolling(window=length).mean()

    up_move = high - high.shift(drift)
    down_move = low.shift(drift) - low
    pos_dm = pd.Series(
        np.where((up_move > down_move) & (up_move > 0), up_move, 0),
        index=close.index,
    )
    neg_dm = pd.Series(
        np.where((down_move > up_move) & (down_move > 0), down_move, 0),
        index=close.index,
    )

    alpha = 1 / length
    pos_dm_ema = pos_dm.ewm(alpha=alpha, adjust=False).mean()
    neg_dm_ema = neg_dm.ewm(alpha=alpha, adjust=False).mean()

    k = scalar / atr
    dmp = k * pos_dm_ema
    dmn = k * neg_dm_ema

    denominator = (dmp + dmn).replace(0, np.nan)
    dx = scalar * (dmp - dmn).abs() / denominator
    adx = dx.ewm(alpha=1 / signal_length, adjust=False).mean()

    columns = {
        "adx": adx,
        "dmp": dmp,
        "dmn": dmn,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )
    return result


average_directional_index.__doc__ = """
Name:
    Average Directional Index

Description:
    Average Directional Movement (ADX).

Sources:
    Bamboo TA implementation in bamboo_ta.trend.average_directional_index. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    signal_length = int(signal_length) if signal_length and signal_length > 0 else length
    drift = max(int(drift), 1)
    scalar = float(scalar) if scalar else 100.0
    min_period = max(length, signal_length) + drift
    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

Availability:
    Leading missing rows on the default reference input: 13
    (adx, dmp, dmn).

Interpretation:
    Read adx alongside dmp on the same row. The individual fields are described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - signal_length (int | None): SIGNAL window in bars. Default is None.
    - scalar (float): Scale factor applied to the calculation. Default is 100.
    - drift (int): Distance in bars used for lagged comparisons. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``adx``, ``dmp``, ``dmn``.

Column meaning + practical usage:
    adx:
        Trend strength independent of direction. Compare DMP and DMN for direction.
    dmp:
        Positive directional movement component. Compare with DMN.
    dmn:
        Negative directional movement component. Compare with DMP.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['adx', 'dmp', 'dmn']
    df[columns] = bta.average_directional_index(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.average_directional_index(df['high'], df['low'], df['close'])
    df['custom_adx'] = result['adx']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.average_directional_index(df['high'], df['low'], df['close']).add_prefix('average_directional_index_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'adx']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.average_directional_index()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("average_directional_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the average_directional_index indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the average_directional_index indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["average_directional_index"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
