"""Closed-candle Trend Sentiment calculation."""

import pandas as pd

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def trend_sentiment(
    close: pd.Series,
    length: int = 20,
    smoothing: int = 2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Smooth the fraction of rising closes twice, treating an unobserved first change as zero."""
    positive(length=length, smoothing=smoothing)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    value = mean(mean(choose(close > close.shift(), 1, 0), length), smoothing)
    result = pd.DataFrame({"trse_value": value}, index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


trend_sentiment.__doc__ = """
Name:
    Trend Sentiment

Description:
    Smooth the fraction of rising closes twice, treating an unobserved first change as zero.

Sources:
    Trend Sentiment by racer8, Pine v4, revision 205070 (MPL-2.0).
    https://www.tradingview.com/script/WbJoW057/

Formula:
    value = mean(mean(choose(close > close.shift(), 1, 0), length), smoothing)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: trse_value=20.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Smooth the fraction of rising closes twice, treating an unobserved first change as zero.
    Read the current row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - smoothing (int): Smoothing in bars. Default is 2.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns trse_value.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    trse_value:
        Value of value on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['trse_value']] = bta.trend_sentiment(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.trend_sentiment(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("trend_sentiment", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(trend_sentiment)


if __name__ == "__main__":
    test()
