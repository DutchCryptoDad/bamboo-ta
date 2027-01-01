"""Bamboo TA calculations for doji pattern."""

# -*- coding: utf-8 -*-
import pandas as pd
from bamboo_ta.utils import (
    get_offset,
    verify_series,
    resolve_fillna,
    apply_offset_and_fill,
    calculate_sma,
)


def doji_pattern(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    factor: float = 10.0,
    scalar: float = 100.0,
    asint: bool = True,
    naive: bool = False,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Candle Type: Doji."""
    length = int(length) if length and length > 0 else 10
    factor = float(factor) if factor else 10.0
    scalar = float(scalar) if scalar else 100.0
    open_ = verify_series(open_, length)
    high = verify_series(high, length)
    low = verify_series(low, length)
    close = verify_series(close, length)
    offset = get_offset(offset)

    if open_ is None or high is None or low is None or close is None:
        return None

    body = (close - open_).abs()
    hl_range = (high - low).abs()

    # Calculate SMA of high-low range
    hl_range_avg = calculate_sma(hl_range, window=length)

    doji = body < 0.01 * factor * hl_range_avg

    if naive:
        naive_vals = (body <= 0.01 * factor * hl_range).to_numpy()
        doji.iloc[: length + 1] = naive_vals[: length + 1]

    if asint:
        doji = scalar * doji.astype(int)

    doji.name = f"{prefix}CDL_DOJI_{length}_{0.01 * factor}"

    fill_value = resolve_fillna(fillna)
    return apply_offset_and_fill(doji, offset=offset, fillna=fill_value)


doji_pattern.__doc__ = """
Name:
    Candle Type: Doji

Description:
    A Doji candle occurs when the opening and closing prices are nearly equal,
        producing a very small candle body.  The body is considered Doji when it is
        shorter than a specified percentage (default 10 %) of the average high-low
        range over the preceding N bars.  Doji candles signal indecision in the
        market and are often interpreted as potential reversal signals, especially
        when they appear after a trend.

        Key Features:
        - Identifies indecision candles where open ≈ close
        - Body threshold is relative to a rolling average range (adaptive)
        - Returns a scaled integer (0 / scalar) or boolean signal
        - Optional naive pre-fill for the initial warm-up period

Formula:
    avg_range = SMA(high - low, length)
        body      = abs(close - open)
        is_doji   = body < (factor / 100) * avg_range

Sources:
    Bamboo TA implementation in bamboo_ta.candles.doji_pattern. See Description and More info
    for background and references.

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in CDL_DOJI_10_0.1 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - factor (float): Used in 0.01 * factor. Default is 10.0.
    - scalar (float): Scale factor applied to the calculation. Default is 100.0.
    - asint (bool): Return integer flags for conditions. Default is True.
    - naive (bool): Enable the naive option when true. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``CDL_DOJI_10_0.1``.

Column meaning + practical usage:
    CDL_DOJI_10_0.1:
        Track changes in CDL_DOJI_10_0.1 between valid observations. Preserve missing values
        when comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['CDL_DOJI_10_0.1'] = bta.doji_pattern(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.doji_pattern(df['open'], df['high'], df['low'], df['close'])
    df['custom_doji_pattern'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.doji_pattern(df['open'], df['high'], df['low'], df['close']).rename('doji_pattern_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.doji_pattern()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'CDL_DOJI_10_0.1']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("doji_pattern", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/d/doji.asp
"""


def test():
    """
    Test function for the doji_pattern indicator.
    """
    from bamboo_ta import test_indicator

    test_indicator(globals()["doji_pattern"])


if __name__ == "__main__":
    test()
