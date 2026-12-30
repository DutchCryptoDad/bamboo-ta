"""Closed-candle Three Bar Triangle calculation."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def three_bar_triangle(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    depth: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Require interior candles strictly inside the anchor then confirm a directional close beyond the previous range."""
    positive(depth=depth)
    if depth < 2:
        raise ValueError("depth must be at least two")
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            high,
            low,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    inside = (highest(high.shift(), depth - 1) < high.shift(depth)) & (
        lowest(low.shift(), depth - 1) > low.shift(depth)
    )
    bull = inside & (close > open_) & (close > close.shift()) & (close > high.shift())
    bear = inside & (close < open_) & (close < close.shift()) & (close < low.shift())
    result = pd.DataFrame(
        {"tbt_bull": bull.astype(int), "tbt_bear": bear.astype(int)}, index=open_.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


three_bar_triangle.__doc__ = """
Name:
    Three Bar Triangle

Description:
    Require interior candles strictly inside the anchor then confirm a directional close
    beyond the previous range.

Sources:
    3 Bar Triangle Breakout by simtrader19a, Pine v4, revision 206711 (MPL-2.0).
    https://www.tradingview.com/script/Y18AgFJS/

Formula:
    inside = (highest(high.shift(), depth - 1) < high.shift(depth)) & (lowest(low.shift(),
    depth - 1) > low.shift(depth))
    bull = inside & (close > open_) & (close > close.shift()) & (close > high.shift())
    bear = inside & (close < open_) & (close < close.shift()) & (close < low.shift())

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: tbt_bull=0, tbt_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Require interior candles strictly inside the anchor then confirm a directional close
    beyond the previous range. Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - depth (int): Depth in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns tbt_bull, tbt_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    tbt_bull:
        Event flag for bull (1 when true, otherwise 0).
    tbt_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['tbt_bull', 'tbt_bear']] = bta.three_bar_triangle(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.three_bar_triangle(depth=4, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("three_bar_triangle", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(three_bar_triangle)


if __name__ == "__main__":
    test()
