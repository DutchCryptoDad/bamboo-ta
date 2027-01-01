"""Bamboo TA calculations for hansen heiken ashi."""

# -*- coding: utf-8 -*-
# hansen_heiken_ashi.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_sma,
    finalize_dataframe,
)


def hansen_heiken_ashi(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 6,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Hansen Heiken Ashi — SMA-smoothed Heiken Ashi candles."""
    # Validate inputs
    min_length = max(2, period)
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

    # Calculate Hansen Heiken Ashi Close (average of OHLC)
    hha_close = (o + h + low_price_value + c) / 4

    # Calculate Hansen Heiken Ashi Open (shifted version)
    hha_open = (o.shift(2) + c.shift(2)) / 2

    # Calculate Hansen Heiken Ashi High/Low
    hha_high = pd.concat([o, c, h], axis=1).max(axis=1)
    hha_low = pd.concat([o, c, low_price_value], axis=1).min(axis=1)

    # Apply SMA smoothing
    hha_close_smooth = calculate_sma(hha_close, window=period)
    hha_open_smooth = calculate_sma(hha_open, window=period)
    hha_high_smooth = calculate_sma(hha_high, window=period)
    hha_low_smooth = calculate_sma(hha_low, window=period)

    columns = {
        "hha_open": hha_open_smooth,
        "hha_high": hha_high_smooth,
        "hha_low": hha_low_smooth,
        "hha_close": hha_close_smooth,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


hansen_heiken_ashi.__doc__ = """
Name:
    Hansen Heiken Ashi

Description:
    A modified Heiken Ashi variant that applies SMA smoothing to the candle
        components for noise reduction.  The open is calculated with a two-bar
        shift (using the prior bar's open/close average), then each component
        (open, high, low, close) is smoothed with a simple moving average of
        the specified period.  This produces calmer, trend-following candles
        compared to standard Heiken Ashi.

        Key Features:
        - Open uses a 2-bar shifted midpoint for smoother continuity
        - SMA smoothing applied to all four OHLC components
        - Less reactive than standard HA; suited for trend-following strategies
        - Warm-up period = max(2, period) bars

Formula:
    hha_close = (open + high + low + close) / 4
        hha_open  = (open[t-2] + close[t-2]) / 2
        hha_high  = max(open, close, high)
        hha_low   = min(open, close, low)
        Each component → SMA(component, period)

Sources:
    Bamboo TA implementation in bamboo_ta.candles.hansen_heiken_ashi. See Description and More
    info for background and references.

Availability:
    Leading missing rows on the default reference input: 7
    (hha_open); 5 (hha_high, hha_low, hha_close).

Interpretation:
    Read hha_open alongside hha_high on the same row. The individual fields are described
    below.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 6.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``hha_open``, ``hha_high``, ``hha_low``, ``hha_close``.

Column meaning + practical usage:
    hha_open:
        Calculation in local variables: calculate_sma(hha_open, window=period)
    hha_high:
        Calculation in local variables: calculate_sma(hha_high, window=period)
    hha_low:
        Calculation in local variables: calculate_sma(hha_low, window=period)
    hha_close:
        Calculation in local variables: calculate_sma(hha_close, window=period)

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['hha_open', 'hha_high', 'hha_low', 'hha_close']
    df[columns] = bta.hansen_heiken_ashi(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.hansen_heiken_ashi(df['open'], df['high'], df['low'], df['close'])
    df['custom_hha_open'] = result['hha_open']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.hansen_heiken_ashi(df['open'], df['high'], df['low'], df['close']).add_prefix('hansen_heiken_ashi_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.hansen_heiken_ashi()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'hha_open']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hansen_heiken_ashi", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/h/heikenashi.asp
"""


def test():
    """
    Test function for the hansen_heiken_ashi indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the hansen_heiken_ashi indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from the package root
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["hansen_heiken_ashi"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
