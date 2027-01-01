"""Closed-candle Hurst Pivot Cycles calculation."""

import pandas as pd

from bamboo_ta._chart_windows import trough
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def hurst_pivot_cycles(
    low: pd.Series,
    depth: int = 5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Mark confirmed swing lows at the first three dyadic scales. Confirmation takes one full depth on the right at each scale."""
    positive(depth=depth)
    if any(verify_series(x, 1) is None for x in (low,)):
        return None
    low = low.astype(float)
    short = trough(low, depth)
    medium = trough(low, 2 * depth)
    long_cycle = trough(low, 4 * depth)
    result = pd.DataFrame(
        {
            "hpc_short": short.astype(int),
            "hpc_medium": medium.astype(int),
            "hpc_long_cycle": long_cycle.astype(int),
        },
        index=low.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


hurst_pivot_cycles.__doc__ = """
Name:
    Hurst Pivot Cycles

Description:
    Mark confirmed swing lows at the first three dyadic scales. Confirmation takes one full
    depth on the right at each scale.

Sources:
    Hurst Diamond Notation Pivots by BarefootJoey, Pine v5, revision 2254 (MPL-2.0).
    https://www.tradingview.com/script/DaukfrmD/

Formula:
    short = trough(low, depth)
    medium = trough(low, 2 * depth)
    long_cycle = trough(low, 4 * depth)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: hpc_short=0, hpc_medium=0, hpc_long_cycle=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Mark confirmed swing lows at the first three dyadic scales. Read the current row before
    applying any shift or fill.

Parameters:
    - low (pd.Series): Candle low values.
    - depth (int): Depth in bars. Default is 5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hpc_short, hpc_medium, hpc_long_cycle.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    hpc_short:
        Event flag for short (1 when true, otherwise 0).
    hpc_medium:
        Event flag for medium (1 when true, otherwise 0).
    hpc_long_cycle:
        Event flag for long cycle (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['hpc_short', 'hpc_medium', 'hpc_long_cycle']] = bta.hurst_pivot_cycles(df['low'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.hurst_pivot_cycles(depth=6, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hurst_pivot_cycles", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(hurst_pivot_cycles)


if __name__ == "__main__":
    test()
