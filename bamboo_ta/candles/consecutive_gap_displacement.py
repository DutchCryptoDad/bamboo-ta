"""Closed-candle Consecutive Gap Displacement calculation."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def consecutive_gap_displacement(
    high: pd.Series,
    low: pd.Series,
    delay: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Require two consecutive directional three-bar gaps and report after the specified delay."""
    positive(delay=delay)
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
    bull = (low.shift(delay) > high.shift(delay + 2)) & (
        low.shift(delay + 1) > high.shift(delay + 3)
    )
    bear = (high.shift(delay) < low.shift(delay + 2)) & (
        high.shift(delay + 1) < low.shift(delay + 3)
    )
    result = pd.DataFrame(
        {"cgd_bull": bull.astype(int), "cgd_bear": bear.astype(int)}, index=high.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


consecutive_gap_displacement.__doc__ = """
Name:
    Consecutive Gap Displacement

Description:
    Require two consecutive directional three-bar gaps and report after the specified delay.

Sources:
    Displacement (Two FVGs) by elScipio, Pine v5, revision 1309 (MPL-2.0).
    https://www.tradingview.com/script/fgMo64tR/

Formula:
    bull = (low.shift(delay) > high.shift(delay + 2)) & (low.shift(delay + 1) >
    high.shift(delay + 3))
    bear = (high.shift(delay) < low.shift(delay + 2)) & (high.shift(delay + 1) <
    low.shift(delay + 3))

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: cgd_bull=0, cgd_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Require two consecutive directional three-bar gaps and report after the specified delay.
    Read the current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - delay (int): Delay in bars. Default is 1.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns cgd_bull, cgd_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    cgd_bull:
        Event flag for bull (1 when true, otherwise 0).
    cgd_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['cgd_bull', 'cgd_bear']] = bta.consecutive_gap_displacement(df['high'], df['low'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.consecutive_gap_displacement(delay=2, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("consecutive_gap_displacement", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(consecutive_gap_displacement)


if __name__ == "__main__":
    test()
