"""Bamboo TA calculations for price transforms."""

# -*- coding: utf-8 -*-
import pandas as pd
from bamboo_ta.utils import get_offset, verify_series, resolve_fillna, apply_offset_and_fill


def midpoint(
    close: pd.Series,
    length: int = 2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Midpoint — rolling average of rolling max and min."""
    length = int(length) if length and length > 0 else 2
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    mid = 0.5 * (close.rolling(length).max() + close.rolling(length).min())
    mid.name = f"{prefix}MIDPOINT_{length}"

    fill_value = resolve_fillna(fillna)
    return apply_offset_and_fill(mid, offset=offset, fillna=fill_value)


def midprice(
    high: pd.Series,
    low: pd.Series,
    length: int = 2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Midprice — midpoint of rolling high and rolling low."""
    length = int(length) if length and length > 0 else 2
    high = verify_series(high, length)
    low = verify_series(low, length)
    offset = get_offset(offset)

    if high is None or low is None:
        return None

    mid = 0.5 * (high.rolling(length).max() + low.rolling(length).min())
    mid.name = f"{prefix}MIDPRICE_{length}"

    fill_value = resolve_fillna(fillna)
    return apply_offset_and_fill(mid, offset=offset, fillna=fill_value)


def weighted_close_price(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Weighted Close Price (WCP) — (H + L + 2C) / 4."""
    high = verify_series(high, 1)
    low = verify_series(low, 1)
    close = verify_series(close, 1)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    wcp = (high + low + 2 * close) / 4
    wcp.name = f"{prefix}WCP"

    fill_value = resolve_fillna(fillna)
    return apply_offset_and_fill(wcp, offset=offset, fillna=fill_value)


def hl2(
    high: pd.Series,
    low: pd.Series,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """HL2 (Median Price) — (High + Low) / 2."""
    high = verify_series(high, 1)
    low = verify_series(low, 1)
    offset = get_offset(offset)

    if high is None or low is None:
        return None

    res = (high + low) / 2
    res.name = f"{prefix}HL2"

    fill_value = resolve_fillna(fillna)
    return apply_offset_and_fill(res, offset=offset, fillna=fill_value)


def hlc3(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """HLC3 (Typical Price) — (High + Low + Close) / 3."""
    high = verify_series(high, 1)
    low = verify_series(low, 1)
    close = verify_series(close, 1)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    res = (high + low + close) / 3
    res.name = f"{prefix}HLC3"

    fill_value = resolve_fillna(fillna)
    return apply_offset_and_fill(res, offset=offset, fillna=fill_value)


def ohlc4(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """OHLC4 (Average Price) — (Open + High + Low + Close) / 4."""
    open_ = verify_series(open_, 1)
    high = verify_series(high, 1)
    low = verify_series(low, 1)
    close = verify_series(close, 1)
    offset = get_offset(offset)

    if open_ is None or high is None or low is None or close is None:
        return None

    res = (open_ + high + low + close) / 4
    res.name = f"{prefix}OHLC4"

    fill_value = resolve_fillna(fillna)
    return apply_offset_and_fill(res, offset=offset, fillna=fill_value)


midpoint.__doc__ = """
Name:
    Midpoint

Description:
    The Midpoint calculates the average of the highest and lowest values
        of the close series over a rolling period of `length` bars.  It is
        equivalent to the midpoint of the price range over the window and is
        useful as a baseline or symmetric centre point for range-based strategies.

Formula:
    midpoint = (rolling_max(close, length) + rolling_min(close, length)) / 2

Sources:
    Bamboo TA implementation in bamboo_ta.candles.price_transforms. See Description and More
    info for background and references.

Availability:
    Default reference input, before filling or shifting: 1 leading missing rows.

Interpretation:
    Track changes in MIDPOINT_2 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 2.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``MIDPOINT_2``.

Column meaning + practical usage:
    MIDPOINT_2:
        Track changes in MIDPOINT_2 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['MIDPOINT_2'] = bta.midpoint(df['close'])

    # Method 2: Named result and custom column
    result = bta.midpoint(df['close'])
    df['custom_midpoint'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.midpoint(df['close']).rename('midpoint_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.midpoint()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'MIDPOINT_2']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("midpoint", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


midprice.__doc__ = """
Name:
    Midprice

Description:
    The Midprice calculates the midpoint between the highest high and the
        lowest low over a rolling lookback window.  Unlike Midpoint (which uses
        a single close series), Midprice uses separate high and low series to
        represent the centre of the full price range.

Formula:
    midprice = (rolling_max(high, length) + rolling_min(low, length)) / 2

Sources:
    Bamboo TA implementation in bamboo_ta.candles.price_transforms. See Description and More
    info for background and references.

Availability:
    Default reference input, before filling or shifting: 1 leading missing rows.

Interpretation:
    Track changes in MIDPRICE_2 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - length (int): Primary lookback length. Default is 2.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``MIDPRICE_2``.

Column meaning + practical usage:
    MIDPRICE_2:
        Track changes in MIDPRICE_2 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['MIDPRICE_2'] = bta.midprice(df['high'], df['low'])

    # Method 2: Named result and custom column
    result = bta.midprice(df['high'], df['low'])
    df['custom_midprice'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.midprice(df['high'], df['low']).rename('midprice_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.midprice()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'MIDPRICE_2']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("midprice", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


weighted_close_price.__doc__ = """
Name:
    Weighted Close Price (WCP)

Description:
    The Weighted Close Price computes a weighted average of high, low, and
        close, giving double weight to the close price.  This emphasises closing
        sentiment while still accounting for the bar's full range.

Formula:
    WCP = (high + low + 2 * close) / 4

Sources:
    Bamboo TA implementation in bamboo_ta.candles.price_transforms. See Description and More
    info for background and references.

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in WCP between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``WCP``.

Column meaning + practical usage:
    WCP:
        Track changes in WCP between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['WCP'] = bta.weighted_close_price(df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.weighted_close_price(df['high'], df['low'], df['close'])
    df['custom_weighted_close_price'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.weighted_close_price(df['high'], df['low'], df['close']).rename('weighted_close_price_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'WCP']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.weighted_close_price()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("weighted_close_price", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


hl2.__doc__ = """
Name:
    HL2 (Median Price)

Description:
    HL2 is the simplest OHLC-derived price, computing the arithmetic mean
        of the high and low for each bar.  It represents the midpoint of each
        candle and is often called the Median Price or Bar Center.  It is used
        as input to many indicators (Keltner channel, ADX, Ichimoku) and as a
        clean representative price that equally weights high and low.

Formula:
    HL2 = (high + low) / 2

Sources:
    Bamboo TA implementation in bamboo_ta.candles.price_transforms. See Description and More
    info for background and references.

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in HL2 between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``HL2``.

Column meaning + practical usage:
    HL2:
        Track changes in HL2 between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['HL2'] = bta.hl2(df['high'], df['low'])

    # Method 2: Named result and custom column
    result = bta.hl2(df['high'], df['low'])
    df['custom_hl2'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.hl2(df['high'], df['low']).rename('hl2_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.hl2()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'HL2']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hl2", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


hlc3.__doc__ = """
Name:
    HLC3 (Typical Price)

Description:
    HLC3, also known as the Typical Price, is the arithmetic average of the
        high, low, and close.  It is the widely-used representative price for
        each bar and is the foundation of indicators such as the Money Flow Index
        (MFI) and the Commodity Channel Index (CCI).

Formula:
    HLC3 = (high + low + close) / 3

Sources:
    Bamboo TA implementation in bamboo_ta.candles.price_transforms. See Description and More
    info for background and references.

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in HLC3 between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``HLC3``.

Column meaning + practical usage:
    HLC3:
        Track changes in HLC3 between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['HLC3'] = bta.hlc3(df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.hlc3(df['high'], df['low'], df['close'])
    df['custom_hlc3'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.hlc3(df['high'], df['low'], df['close']).rename('hlc3_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'HLC3']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.hlc3()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hlc3", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


ohlc4.__doc__ = """
Name:
    OHLC4 (Average Price)

Description:
    OHLC4 is the simple arithmetic mean of the open, high, low, and close
        prices for each bar.  It is the most inclusive single-bar price average
        and is also called the Average Price.  Because the open is included,
        OHLC4 is slightly more responsive to gap-opens than HLC3 or HL2.

Formula:
    OHLC4 = (open + high + low + close) / 4

Sources:
    Bamboo TA implementation in bamboo_ta.candles.price_transforms. See Description and More
    info for background and references.

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in OHLC4 between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``OHLC4``.

Column meaning + practical usage:
    OHLC4:
        Track changes in OHLC4 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['OHLC4'] = bta.ohlc4(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and custom column
    result = bta.ohlc4(df['open'], df['high'], df['low'], df['close'])
    df['custom_ohlc4'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.ohlc4(df['open'], df['high'], df['low'], df['close']).rename('ohlc4_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.ohlc4()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'OHLC4']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ohlc4", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the price_transforms indicators.
    """
    from bamboo_ta import test_indicator

    test_indicator(globals()["midprice"])
    test_indicator(globals()["weighted_close_price"])
    test_indicator(globals()["hl2"])
    test_indicator(globals()["hlc3"])


if __name__ == "__main__":
    test()
