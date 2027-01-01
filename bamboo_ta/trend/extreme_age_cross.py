"""Closed-candle Extreme Age Cross calculation."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up, highest, lowest, since
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def extreme_age_cross(
    high: pd.Series,
    low: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare ages of fresh two-window lows and highs and flag changes in their ordering."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    bottom = since((low < lowest(low.shift(), length)) & (low <= lowest(low.shift(length), length)))
    top = since(
        (high > highest(high.shift(), length)) & (high >= highest(high.shift(length), length))
    )
    bull = cross_up(bottom - top)
    bear = cross_down(bottom - top)
    result = pd.DataFrame(
        {
            "eac_bottom": bottom,
            "eac_top": top,
            "eac_bull": bull.astype(int),
            "eac_bear": bear.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


extreme_age_cross.__doc__ = """
Name:
    Extreme Age Cross

Description:
    Compare ages of fresh two-window lows and highs and flag changes in their ordering.

Sources:
    Top Bottom by ceyhun, Pine v4, revision 237031 (MPL-2.0).
    https://www.tradingview.com/script/yW9GYWKx/

Formula:
    bottom = since((low < lowest(low.shift(), length)) & (low <= lowest(low.shift(length),
    length)))
    top = since((high > highest(high.shift(), length)) & (high >= highest(high.shift(length),
    length)))
    bull = cross_up(bottom - top)
    bear = cross_down(bottom - top)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: eac_bottom=17, eac_top=67, eac_bull=0, eac_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Compare ages of fresh two-window lows and highs and flag changes in their ordering. Read
    the current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns eac_bottom, eac_top, eac_bull, eac_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    eac_bottom:
        Value of bottom on the current candle.
    eac_top:
        Value of top on the current candle.
    eac_bull:
        Event flag for bull (1 when true, otherwise 0).
    eac_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['eac_bottom', 'eac_top', 'eac_bull', 'eac_bear']] = bta.extreme_age_cross(df['high'], df['low'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.extreme_age_cross(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("extreme_age_cross", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(extreme_age_cross)


if __name__ == "__main__":
    test()
