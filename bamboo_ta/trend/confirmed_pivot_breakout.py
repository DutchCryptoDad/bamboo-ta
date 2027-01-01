"""Closed-candle Confirmed Pivot Breakout calculation."""

import pandas as pd

from bamboo_ta._chart_windows import last_high
from bamboo_ta._pine_series import cross_down, cross_up
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def confirmed_pivot_breakout(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    depth: int = 5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare closing prices with confirmed pivot levels on their availability bars. No display offsets."""
    positive(depth=depth)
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
    peak = last_high(high, depth, depth)
    floor = -last_high(-low, depth, depth)
    bull = cross_up(close - peak)
    bear = cross_down(close - floor)
    result = pd.DataFrame(
        {
            "cpb_peak": peak,
            "cpb_floor": floor,
            "cpb_bull": bull.astype(int),
            "cpb_bear": bear.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


confirmed_pivot_breakout.__doc__ = """
Name:
    Confirmed Pivot Breakout

Description:
    Compare closing prices with confirmed pivot levels on their availability bars. No display
    offsets.

Sources:
    Pivot Breakout High&Low Signals [JPT] by Jos-ProTrader, Pine v6, revision 208736 (MPL-2.0).
    https://www.tradingview.com/script/ZlMxpDG8/

Formula:
    peak = last_high(high, depth, depth)
    floor = -last_high(-low, depth, depth)
    bull = cross_up(close - peak)
    bear = cross_down(close - floor)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: cpb_peak=14, cpb_floor=29, cpb_bull=0, cpb_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Compare closing prices with confirmed pivot levels on their availability bars. Read the
    current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - depth (int): Depth in bars. Default is 5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns cpb_peak, cpb_floor, cpb_bull, cpb_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    cpb_peak:
        Value of peak on the current candle.
    cpb_floor:
        Value of floor on the current candle.
    cpb_bull:
        Event flag for bull (1 when true, otherwise 0).
    cpb_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['cpb_peak', 'cpb_floor', 'cpb_bull', 'cpb_bear']] = bta.confirmed_pivot_breakout(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.confirmed_pivot_breakout(depth=6, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("confirmed_pivot_breakout", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(confirmed_pivot_breakout)


if __name__ == "__main__":
    test()
