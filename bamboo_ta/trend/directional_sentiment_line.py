"""Closed-candle Directional Sentiment Line calculation."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest, mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def directional_sentiment_line(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 75,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare closes with trailing extremes of the average high and low."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    upper = mean(high, length)
    lower = mean(low, length)
    above = close > highest(upper, length)
    below = close < lowest(lower, length)
    result = pd.DataFrame(
        {
            "dsl_upper": upper,
            "dsl_lower": lower,
            "dsl_above": above.astype(int),
            "dsl_below": below.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


directional_sentiment_line.__doc__ = """
Name:
    Directional Sentiment Line

Description:
    Compare closes with trailing extremes of the average high and low.

Sources:
    Directional Sentiment Line by Steversteves, Pine v5, revision 2541 (MPL-2.0).
    https://www.tradingview.com/script/TqT9WE4n/

Formula:
    upper = mean(high, length)
    lower = mean(low, length)
    above = close > highest(upper, length)
    below = close < lowest(lower, length)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: dsl_upper=74, dsl_lower=74, dsl_above=0, dsl_below=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Compare closes with trailing extremes of the average high and low. Read the current row
    before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 75.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dsl_upper, dsl_lower, dsl_above, dsl_below.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    dsl_upper:
        Value of upper on the current candle.
    dsl_lower:
        Value of lower on the current candle.
    dsl_above:
        Event flag for above (1 when true, otherwise 0).
    dsl_below:
        Event flag for below (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['dsl_upper', 'dsl_lower', 'dsl_above', 'dsl_below']] = bta.directional_sentiment_line(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.directional_sentiment_line(length=77, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("directional_sentiment_line", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(directional_sentiment_line)


if __name__ == "__main__":
    test()
