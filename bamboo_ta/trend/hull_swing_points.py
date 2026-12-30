"""Closed-candle Hull Swing Points calculation."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_stats import hull
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def hull_swing_points(
    high: pd.Series,
    low: pd.Series,
    length: int = 5,
    window: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Detect when Hull highs and lows equal their respective rolling extremes."""
    positive(length=length, window=window)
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
    smooth_high = hull(high, length)
    smooth_low = hull(low, length)
    peak = highest(smooth_high, window)
    floor = lowest(smooth_low, window)
    top = peak == smooth_high
    bottom = floor == smooth_low
    result = pd.DataFrame(
        {
            "hsp_peak": peak,
            "hsp_floor": floor,
            "hsp_top": top.astype(int),
            "hsp_bottom": bottom.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


hull_swing_points.__doc__ = """
Name:
    Hull Swing Points

Description:
    Detect when Hull highs and lows equal their respective rolling extremes.

Sources:
    Hma Swing Points | viResearch by viResearch, Pine v5, revision 174276 (MPL-2.0).
    https://www.tradingview.com/script/5uXm51B0/

Formula:
    smooth_high = hull(high, length)
    smooth_low = hull(low, length)
    peak = highest(smooth_high, window)
    floor = lowest(smooth_low, window)
    top = peak == smooth_high
    bottom = floor == smooth_low

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: hsp_peak=5, hsp_floor=5, hsp_top=0, hsp_bottom=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Detect when Hull highs and lows equal their respective rolling extremes. Read the current
    row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 5.
    - window (int): Window in bars. Default is 30.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hsp_peak, hsp_floor, hsp_top, hsp_bottom.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    hsp_peak:
        Value of peak on the current candle.
    hsp_floor:
        Value of floor on the current candle.
    hsp_top:
        Event flag for top (1 when true, otherwise 0).
    hsp_bottom:
        Event flag for bottom (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['hsp_peak', 'hsp_floor', 'hsp_top', 'hsp_bottom']] = bta.hull_swing_points(df['high'], df['low'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.hull_swing_points(length=9, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hull_swing_points", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(hull_swing_points)


if __name__ == "__main__":
    test()
