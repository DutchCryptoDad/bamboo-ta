"""Bamboo TA calculations for smoothed heiken ashi."""

# -*- coding: utf-8 -*-
# smoothed_heiken_ashi.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_ema,
    finalize_dataframe,
)


def smoothed_heiken_ashi(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    len_: int = 10,
    len2: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Smoothed Heiken Ashi candles with double EMA smoothing."""
    # Validate inputs
    min_length = max(2, len_, len2)
    open_ = verify_series(open_, min_length)
    high = verify_series(high, min_length)
    low = verify_series(low, min_length)
    close = verify_series(close, min_length)
    offset = get_offset(offset)

    if open_ is None or high is None or low is None or close is None:
        return None

    # Create working copies
    o = open_.copy()
    h = high.copy()
    low_price_value = low.copy()
    c = close.copy()

    # First level smoothing using EMA on original OHLC prices
    ema_open = calculate_ema(o, span=len_)
    ema_high = calculate_ema(h, span=len_)
    ema_low = calculate_ema(low_price_value, span=len_)
    ema_close = calculate_ema(c, span=len_)

    # Compute first-level Heiken Ashi Close
    ha_close = (ema_open + ema_high + ema_low + ema_close) / 4

    # Compute first-level Heiken Ashi Open (cumulative average)
    m = len(close)
    ha_open = np.full(m, np.nan)
    ha_open[0] = (ema_open.iloc[0] + ema_close.iloc[0]) / 2

    ha_close_values = ha_close.to_numpy()
    for i in range(1, m):
        ha_open[i] = (ha_open[i - 1] + ha_close_values[i - 1]) / 2

    ha_open = pd.Series(ha_open, index=close.index)

    # Compute ha_high and ha_low
    ha_high = pd.concat([ema_high, ha_open, ha_close], axis=1).max(axis=1)
    ha_low = pd.concat([ema_low, ha_open, ha_close], axis=1).min(axis=1)

    # Second level smoothing on Heiken Ashi values using EMA
    sha_open = calculate_ema(ha_open, span=len2)
    sha_close = calculate_ema(ha_close, span=len2)
    sha_high = calculate_ema(ha_high, span=len2)
    sha_low = calculate_ema(ha_low, span=len2)

    # Calculate color: red if open > close, green otherwise
    sha_color = pd.Series(np.where(sha_open > sha_close, "red", "green"), index=close.index)

    # Create result DataFrame
    columns = {
        "sha_open": sha_open,
        "sha_high": sha_high,
        "sha_low": sha_low,
        "sha_close": sha_close,
        "sha_color": sha_color,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    color_column = next(col for col in columns if col.endswith("sha_color"))

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
        string_columns=[color_column],
    )

    return result


smoothed_heiken_ashi.__doc__ = """
Name:
    Smoothed Heiken Ashi Candles

Description:
    Smoothed Heiken Ashi applies two levels of EMA smoothing to produce
        highly filtered trend candles.  First, EMA smoothing is applied to the
        raw OHLC prices before the Heiken Ashi calculation.  Then a second EMA
        pass is applied to the resulting Heiken Ashi values.  A colour column
        (red/green) is also computed from the final open vs close comparison.

        Key Features:
        - Double EMA smoothing for maximum noise reduction
        - First EMA (len_) applied to raw OHLC before HA computation
        - Second EMA (len2) applied to the HA output
        - sha_color column for direct colour-coding in chart visualizations
        - Best suited for trend identification on higher timeframes

Formula:
    Stage 1: EMA(each OHLC component, len_) → smoothed raw OHLC
        Stage 2: Compute Heiken Ashi from smoothed OHLC
        Stage 3: EMA(each HA component, len2) → final sha values
        sha_color = "red" if sha_open > sha_close else "green"

Sources:
    Bamboo TA implementation in bamboo_ta.candles.smoothed_heiken_ashi. See Description and
    More info for background and references.

Availability:
    Leading missing rows on the default reference input: 0
    (sha_open, sha_high, sha_low, sha_close, sha_color).

Interpretation:
    Read sha_open alongside sha_high on the same row. The individual fields are described
    below.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - len_ (int): Used in max(2, len_, len2). Default is 10.
    - len2 (int): Used in max(2, len_, len2). Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``sha_open``, ``sha_high``, ``sha_low``, ``sha_close``, ``sha_color``.

Column meaning + practical usage:
    sha_open:
        Calculation in local variables: calculate_ema(ha_open, span=len2)
    sha_high:
        Calculation in local variables: calculate_ema(ha_high, span=len2)
    sha_low:
        Calculation in local variables: calculate_ema(ha_low, span=len2)
    sha_close:
        Calculation in local variables: calculate_ema(ha_close, span=len2)
    sha_color:
        Calculation in local variables: pd.Series(np.where(sha_open > sha_close, 'red', 'green'),
        index=close.index)

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['sha_open', 'sha_high', 'sha_low', 'sha_close', 'sha_color']
    df[columns] = bta.smoothed_heiken_ashi(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.smoothed_heiken_ashi(df['open'], df['high'], df['low'], df['close'])
    df['custom_sha_open'] = result['sha_open']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.smoothed_heiken_ashi(df['open'], df['high'], df['low'], df['close']).add_prefix('smoothed_heiken_ashi_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.smoothed_heiken_ashi()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the distribution of sha_color states
    state_counts = df['sha_color'].value_counts(dropna=False)

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("smoothed_heiken_ashi", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/h/heikenashi.asp
"""


def test():
    """
    Test function for the smoothed_heiken_ashi indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the smoothed_heiken_ashi indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["smoothed_heiken_ashi"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
