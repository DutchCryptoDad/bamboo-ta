"""Bamboo TA calculations for heiken ashi."""

# -*- coding: utf-8 -*-
# heiken_ashi.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_ema,
    finalize_dataframe,
)


def heiken_ashi(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    pre_smoothing_period: int | None = None,
    post_smoothing_period: int | None = None,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Heiken Ashi candles with optional EMA pre- and post-smoothing."""
    # Validate inputs
    min_length = max(
        2,
        pre_smoothing_period or 0,
        post_smoothing_period or 0,
    )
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

    # Pre-smoothing if requested
    if pre_smoothing_period is not None and pre_smoothing_period > 0:
        o = calculate_ema(o, span=pre_smoothing_period)
        h = calculate_ema(h, span=pre_smoothing_period)
        low_price_value = calculate_ema(low_price_value, span=pre_smoothing_period)
        c = calculate_ema(c, span=pre_smoothing_period)

    # Calculate Heiken Ashi Close
    ha_close = (o + h + low_price_value + c) / 4

    # Calculate Heiken Ashi Open (cumulative average)
    m = len(close)
    ha_open = np.full(m, np.nan)
    ha_open[0] = (o.iloc[0] + c.iloc[0]) / 2

    for i in range(1, m):
        ha_open[i] = (ha_open[i - 1] + ha_close.iloc[i - 1]) / 2

    ha_open = pd.Series(ha_open, index=close.index)

    # Calculate Heiken Ashi High/Low
    ha_high = pd.concat([ha_open, ha_close, h], axis=1).max(axis=1)
    ha_low = pd.concat([ha_open, ha_close, low_price_value], axis=1).min(axis=1)

    # Post-smoothing if requested
    if post_smoothing_period is not None and post_smoothing_period > 0:
        ha_open = calculate_ema(ha_open, span=post_smoothing_period)
        ha_high = calculate_ema(ha_high, span=post_smoothing_period)
        ha_low = calculate_ema(ha_low, span=post_smoothing_period)
        ha_close = calculate_ema(ha_close, span=post_smoothing_period)

    # Create result DataFrame
    columns = {"ha_open": ha_open, "ha_high": ha_high, "ha_low": ha_low, "ha_close": ha_close}

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


heiken_ashi.__doc__ = """
Name:
    Heiken Ashi

Description:
    Heiken Ashi (Japanese: "average bar") transforms standard OHLC data into
        smoothed candles that emphasise trend direction and filter out minor noise.
        This implementation adds optional EMA pre-smoothing (applied to raw OHLC
        before HA calculation) and/or EMA post-smoothing (applied to the HA
        output), enabling a range from standard HA candles to heavily smoothed
        trend-following candles.

        Key Features:
        - Standard Heiken Ashi calculation
        - Optional EMA pre-smoothing of raw OHLC before HA calculation
        - Optional EMA post-smoothing of HA output values
        - Both smoothing parameters None = standard Heiken Ashi behaviour

Formula:
    HA Close = (open + high + low + close) / 4
        HA Open  = (HA_open[t-1] + HA_close[t-1]) / 2  (cumulative average)
        HA High  = max(high, HA_open, HA_close)
        HA Low   = min(low,  HA_open, HA_close)

Sources:
    Bamboo TA implementation in bamboo_ta.candles.heiken_ashi. See Description and More info
    for background and references.

Availability:
    Leading missing rows on the default reference input: 0
    (ha_open, ha_high, ha_low, ha_close).

Interpretation:
    Read ha_open alongside ha_high on the same row. The individual fields are described below.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - pre_smoothing_period (int | None): PRE SMOOTHING window in bars. Default is None.
    - post_smoothing_period (int | None): POST SMOOTHING window in bars. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ha_open``, ``ha_high``, ``ha_low``, ``ha_close``.

Column meaning + practical usage:
    ha_open:
        ha open (Heiken Ashi). Access this field with result['ha_open'].
    ha_high:
        ha high (Heiken Ashi). Access this field with result['ha_high'].
    ha_low:
        ha low (Heiken Ashi). Access this field with result['ha_low'].
    ha_close:
        ha close (Heiken Ashi). Access this field with result['ha_close'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ha_open', 'ha_high', 'ha_low', 'ha_close']
    df[columns] = bta.heiken_ashi(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.heiken_ashi(df['open'], df['high'], df['low'], df['close'])
    df['custom_ha_open'] = result['ha_open']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.heiken_ashi(df['open'], df['high'], df['low'], df['close']).add_prefix('heiken_ashi_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.heiken_ashi()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'ha_open']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("heiken_ashi", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/h/heikenashi.asp
"""


def test():
    """Test function for the heiken_ashi indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["heiken_ashi"])
    except ImportError:
        print("Error: Could not import test_indicator")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
