"""Closed-candle Volume Trend Sentiment calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_trend_sentiment(
    open_: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 7,
    spread_length: int = 7,
    smoothing: int = 7,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Scale detrended body per volume by twice its population deviation and smooth the result."""
    positive(length=length, spread_length=spread_length, smoothing=smoothing)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    impact = ema(ratio(close - open_, volume), length)
    residual = impact - ema(impact, length)
    value = ratio(residual, 2 * deviation(residual, spread_length))
    signal = mean(value, smoothing)
    result = pd.DataFrame({"vts_value": value, "vts_signal": signal}, index=open_.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_trend_sentiment.__doc__ = """
Name:
    Volume Trend Sentiment

Description:
    Scale detrended body per volume by twice its population deviation and smooth the result.

Sources:
    Volume-Trend Sentiment (VTS) [AlgoAlpha] by AlgoAlpha, Pine v5, revision 182589 (MPL-2.0).
    https://www.tradingview.com/script/DCkbrrHB/

Formula:
    impact = ema(ratio(close - open_, volume), length)
    residual = impact - ema(impact, length)
    value = ratio(residual, 2 * deviation(residual, spread_length))
    signal = mean(value, smoothing)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: vts_value=6, vts_signal=12.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Scale detrended body per volume by twice its population deviation and smooth the result.
    Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 7.
    - spread_length (int): Spread length in bars. Default is 7.
    - smoothing (int): Smoothing in bars. Default is 7.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vts_value, vts_signal.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vts_value:
        Value of value on the current candle.
    vts_signal:
        Value of signal on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vts_value', 'vts_signal']] = bta.volume_trend_sentiment(df['open'], df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.volume_trend_sentiment(length=9, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_trend_sentiment", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_trend_sentiment)


if __name__ == "__main__":
    test()
