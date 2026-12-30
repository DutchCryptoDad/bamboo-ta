"""Bamboo TA calculations for exhaustion bars."""

# -*- coding: utf-8 -*-
# exhaustion_bars.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta.utils import verify_series, get_offset, finalize_dataframe


def exhaustion_bars(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    maj_qual: int = 6,
    maj_len: int = 30,
    min_qual: int = 5,
    min_len: int = 5,
    core_length: int = 4,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Leledc Exhaustion Bars."""
    # Validate inputs
    min_length = max(core_length + 1, maj_len, min_len)
    open_ = verify_series(open_, min_length)
    high = verify_series(high, min_length)
    low = verify_series(low, min_length)
    close = verify_series(close, min_length)
    offset = get_offset(offset)

    if open_ is None or high is None or low is None or close is None:
        return None

    # Initialize output arrays
    leledc_major = np.full(len(close), np.nan, dtype=float)
    leledc_minor = np.full(len(close), np.nan, dtype=float)

    # State tracking variables
    bindex_maj, sindex_maj, trend_maj = 0, 0, 0
    bindex_min, sindex_min = 0, 0

    # Process each bar
    close_values = close.to_numpy()
    open_values = open_.to_numpy()
    high_values = high.to_numpy(dtype=float, na_value=np.nan)
    low_values = low.to_numpy(dtype=float, na_value=np.nan)
    for i in range(len(close)):
        # Insufficient data - skip first bars
        if i < 1 or i - core_length < 0:
            leledc_major[i] = np.nan
            leledc_minor[i] = 0.0
            continue

        # Compare current close to close N periods ago
        if close_values[i] > close_values[i - core_length]:
            bindex_maj += 1
            bindex_min += 1
        elif close_values[i] < close_values[i - core_length]:
            sindex_maj += 1
            sindex_min += 1

        # Major exhaustion bar detection
        update_major = False
        if (
            bindex_maj > maj_qual
            and close_values[i] < open_values[i]
            and high_values[i]
            >= np.fmax.reduce(high_values[max(0, i - maj_len) : i], initial=np.nan)
        ):
            bindex_maj = 0
            trend_maj = 1
            update_major = True
        elif (
            sindex_maj > maj_qual
            and close_values[i] > open_values[i]
            and low_values[i] <= np.fmin.reduce(low_values[max(0, i - maj_len) : i], initial=np.nan)
        ):
            sindex_maj = 0
            trend_maj = -1
            update_major = True

        # Set major exhaustion bar
        if update_major:
            leledc_major[i] = float(trend_maj)
        else:
            leledc_major[i] = float(trend_maj) if trend_maj != 0 else np.nan

        # Minor exhaustion bar detection
        if (
            bindex_min > min_qual
            and close_values[i] < open_values[i]
            and high_values[i]
            >= np.fmax.reduce(high_values[max(0, i - min_len) : i], initial=np.nan)
        ):
            bindex_min = 0
            leledc_minor[i] = -1.0
        elif (
            sindex_min > min_qual
            and close_values[i] > open_values[i]
            and low_values[i] <= np.fmin.reduce(low_values[max(0, i - min_len) : i], initial=np.nan)
        ):
            sindex_min = 0
            leledc_minor[i] = 1.0
        else:
            leledc_minor[i] = 0.0

    # Convert to Series
    leledc_major = pd.Series(leledc_major, index=close.index)
    leledc_minor = pd.Series(leledc_minor, index=close.index)

    columns = {"leledc_major": leledc_major, "leledc_minor": leledc_minor}

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


exhaustion_bars.__doc__ = """
Name:
    Leledc Exhaustion Bars

Description:
    The Leledc Exhaustion Bars indicator identifies potential trend reversals
        by detecting price bars that show extreme momentum with increasing volume
        but are likely near exhaustion.  A multi-bar lookback scores the quality
        of the current bar's movement and compares it against major and minor
        thresholds.

        Key Features:
        - Scores each bar for directional quality over a configurable lookback
        - Separate major (strong) and minor (weaker) exhaustion detection
        - Positive value = upward exhaustion (bearish reversal candidate)
        - Negative value = downward exhaustion (bullish reversal candidate)
        - Fixed-period algorithm suitable for all timeframes

Sources:
    Bamboo TA implementation in bamboo_ta.candles.exhaustion_bars. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_length = max(core_length + 1, maj_len, min_len)
    close_values = close.to_numpy()
    open_values = open_.to_numpy()
    high_values = high.to_numpy(dtype=float, na_value=np.nan)
    low_values = low.to_numpy(dtype=float, na_value=np.nan)
    leledc_major[i] = float(trend_maj)
    leledc_major[i] = float(trend_maj) if trend_maj != 0 else np.nan
    leledc_major = pd.Series(leledc_major, index=close.index)

Availability:
    Leading missing rows on the default reference input: 71
    (leledc_major); 0 (leledc_minor).

Interpretation:
    Read leledc_major alongside leledc_minor on the same row. The individual fields are
    described below.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - maj_qual (int): Used in bindex_maj > maj_qual. Default is 6.
    - maj_len (int): Used in i - maj_len. Default is 30.
    - min_qual (int): Used in bindex_min > min_qual. Default is 5.
    - min_len (int): Used in i - min_len. Default is 5.
    - core_length (int): CORE window in bars. Default is 4.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``leledc_major``, ``leledc_minor``.

Column meaning + practical usage:
    leledc_major:
        leledc major (Leledc Exhaustion Bars). Access this field with result['leledc_major'].
    leledc_minor:
        leledc minor (Leledc Exhaustion Bars). Access this field with result['leledc_minor'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['leledc_major', 'leledc_minor']
    df[columns] = bta.exhaustion_bars(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.exhaustion_bars(df['open'], df['high'], df['low'], df['close'])
    df['custom_leledc_major'] = result['leledc_major']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.exhaustion_bars(df['open'], df['high'], df['low'], df['close']).add_prefix('exhaustion_bars_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.exhaustion_bars()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'leledc_major']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("exhaustion_bars", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.abundancetradinggroup.com/leledc-exhaustion-bar-mt4-indicator/
"""


def test():
    """
    Test function for the exhaustion_bars indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the exhaustion_bars indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["exhaustion_bars"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
