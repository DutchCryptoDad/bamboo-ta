"""Closed-candle Pivot Structure Events calculation."""

import pandas as pd

from bamboo_ta._chart_windows import last_high
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def pivot_structure_events(
    high: pd.Series,
    low: pd.Series,
    depth: int = 2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Classify a new confirmed pivot against its predecessor. The right depth determines the confirmation delay."""
    positive(depth=depth)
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
    peak = last_high(high, depth, depth)
    floor = -last_high(-low, depth, depth)
    higher_high = peak > peak.shift()
    lower_high = peak < peak.shift()
    higher_low = floor > floor.shift()
    lower_low = floor < floor.shift()
    result = pd.DataFrame(
        {
            "pse_higher_high": higher_high.astype(int),
            "pse_lower_high": lower_high.astype(int),
            "pse_higher_low": higher_low.astype(int),
            "pse_lower_low": lower_low.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


pivot_structure_events.__doc__ = """
Name:
    Pivot Structure Events

Description:
    Classify a new confirmed pivot against its predecessor. The right depth determines the
    confirmation delay.

Sources:
    Pivots High Low (HH/HL/LH/LL)/Trend [Anan] by Mohamed3nan, Pine v4, revision 185380 (MPL-2.0).
    https://www.tradingview.com/script/FeY1ei5c/

Formula:
    peak = last_high(high, depth, depth)
    floor = -last_high(-low, depth, depth)
    higher_high = peak > peak.shift()
    lower_high = peak < peak.shift()
    higher_low = floor > floor.shift()
    lower_low = floor < floor.shift()

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: pse_higher_high=0, pse_lower_high=0, pse_higher_low=0, pse_lower_low=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Classify a new confirmed pivot against its predecessor. Read the current row before
    applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - depth (int): Depth in bars. Default is 2.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pse_higher_high, pse_lower_high, pse_higher_low, pse_lower_low.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    pse_higher_high:
        Event flag for higher high (1 when true, otherwise 0).
    pse_lower_high:
        Event flag for lower high (1 when true, otherwise 0).
    pse_higher_low:
        Event flag for higher low (1 when true, otherwise 0).
    pse_lower_low:
        Event flag for lower low (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['pse_higher_high', 'pse_lower_high', 'pse_higher_low', 'pse_lower_low']] = bta.pivot_structure_events(df['high'], df['low'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.pivot_structure_events(depth=3, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("pivot_structure_events", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(pivot_structure_events)


if __name__ == "__main__":
    test()
