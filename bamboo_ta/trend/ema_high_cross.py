"""Closed-candle Ema High Cross calculation."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def ema_high_cross(
    high: pd.Series,
    close: pd.Series,
    length: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare highs against the closing EMA. The source conditions use the EMA alone despite the RSI title."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            close,
        )
    ):
        return None
    high = high.astype(float)
    close = close.astype(float)
    line = ema(close, length)
    bull = cross_up(high - line)
    bear = cross_down(high - line)
    result = pd.DataFrame(
        {"ehc_line": line, "ehc_bull": bull.astype(int), "ehc_bear": bear.astype(int)},
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


ema_high_cross.__doc__ = """
Name:
    Ema High Cross

Description:
    Compare highs against the closing EMA. The source conditions use the EMA alone despite the
    RSI title.

Sources:
    EMA+RSI Pump & Drop Swing Sniper (With Alerts) by mmoiwgg, Pine v4, revision 194086 (MPL-2.0).
    https://www.tradingview.com/script/N5fOzdKC/

Formula:
    line = ema(close, length)
    bull = cross_up(high - line)
    bear = cross_down(high - line)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: ehc_line=0, ehc_bull=0, ehc_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Compare highs against the closing EMA. Read the current row before applying any shift or
    fill.

Parameters:
    - high (pd.Series): Candle high values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ehc_line, ehc_bull, ehc_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    ehc_line:
        Value of line on the current candle.
    ehc_bull:
        Event flag for bull (1 when true, otherwise 0).
    ehc_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['ehc_line', 'ehc_bull', 'ehc_bear']] = bta.ema_high_cross(df['high'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.ema_high_cross(length=52, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ema_high_cross", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(ema_high_cross)


if __name__ == "__main__":
    test()
