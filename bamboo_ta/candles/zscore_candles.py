"""Bamboo TA calculations for zscore candles."""

# -*- coding: utf-8 -*-
import pandas as pd
from bamboo_ta.utils import get_offset, verify_series, finalize_dataframe
from bamboo_ta.utility.z_score import z_score


def zscore_candles(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 30,
    ddof: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Candle Type: Z-Score normalized OHLC candles."""
    length = int(length) if length and length > 0 else 30
    ddof = int(ddof) if ddof and ddof >= 0 and ddof < length else 1
    open_ = verify_series(open_, length)
    high = verify_series(high, length)
    low = verify_series(low, length)
    close = verify_series(close, length)
    offset = get_offset(offset)

    if open_ is None or high is None or low is None or close is None:
        return None

    z_open = z_score(open_, window=length)
    z_high = z_score(high, window=length)
    z_low = z_score(low, window=length)
    z_close = z_score(close, window=length)

    if z_open is None or z_high is None or z_low is None or z_close is None:
        return None

    _props = f"_{length}_{ddof}"
    df = pd.DataFrame(
        {
            f"{prefix}open_Z{_props}": z_open,
            f"{prefix}high_Z{_props}": z_high,
            f"{prefix}low_Z{_props}": z_low,
            f"{prefix}close_Z{_props}": z_close,
        }
    )

    return finalize_dataframe(df, offset=offset, fillna=fillna)


zscore_candles.__doc__ = """
Name:
    Candle Type: Z-Score Candles

Description:
    Normalises each OHLC price series independently using a rolling Z-Score,
        expressing each price in terms of standard deviations from its rolling
        mean.  The result is a set of statistically normalised candles that
        remove absolute price scale, making it easy to compare relative candle
        structure across different assets or timeframes and to identify
        statistically extreme price levels.

Formula:
    Z = (price - SMA(price, length)) / STDEV(price, length, ddof=ddof)
        Applied independently to open, high, low, and close.

Sources:
    Bamboo TA implementation in bamboo_ta.candles.zscore_candles. See Description and More
    info for background and references.

Availability:
    Leading missing rows on the default reference input: 0
    (open_Z_30_1, high_Z_30_1, low_Z_30_1, close_Z_30_1).

Interpretation:
    Read open_Z_30_1 alongside high_Z_30_1 on the same row. The individual fields are
    described below.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - ddof (int): Degrees of freedom subtracted from the sample size in the divisor. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``open_Z_30_1``, ``high_Z_30_1``, ``low_Z_30_1``, ``close_Z_30_1``.

Column meaning + practical usage:
    open_Z_30_1:
        open Z (Candle Type: Z-Score Candles). Access this field with result['open_Z_30_1'].
    high_Z_30_1:
        high Z (Candle Type: Z-Score Candles). Access this field with result['high_Z_30_1'].
    low_Z_30_1:
        low Z (Candle Type: Z-Score Candles). Access this field with result['low_Z_30_1'].
    close_Z_30_1:
        close Z (Candle Type: Z-Score Candles). Access this field with result['close_Z_30_1'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['open_Z_30_1', 'high_Z_30_1', 'low_Z_30_1', 'close_Z_30_1']
    df[columns] = bta.zscore_candles(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.zscore_candles(df['open'], df['high'], df['low'], df['close'])
    df['custom_open_Z_30_1'] = result['open_Z_30_1']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.zscore_candles(df['open'], df['high'], df['low'], df['close']).add_prefix('zscore_candles_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.zscore_candles()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'open_Z_30_1']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("zscore_candles", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Source: Kevin Johnson
"""


def test():
    """
    Test function for the zscore_candles indicator.
    """
    from bamboo_ta import test_indicator

    test_indicator(globals()["zscore_candles"])


if __name__ == "__main__":
    test()
