"""Closed-candle Popgun Pattern calculation."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def popgun_pattern(
    high: pd.Series,
    low: pd.Series,
    depth: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Identify an inside candle engulfed by the current range. Equality counts on either edge. No target execution."""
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
    inside = (high.shift(depth + 1) >= high.shift(depth)) & (
        low.shift(depth + 1) <= low.shift(depth)
    )
    trigger = inside & (high >= high.shift(depth)) & (low <= low.shift(depth))
    result = pd.DataFrame({"pgp_trigger": trigger.astype(int)}, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


popgun_pattern.__doc__ = """
Name:
    Popgun Pattern

Description:
    Identify an inside candle engulfed by the current range. Equality counts on either edge.
    No target execution.

Sources:
    PopGun Trading, PG Pattern Detector by Roul_Charts, Pine v5, revision 3770 (MPL-2.0).
    https://www.tradingview.com/script/zzIXINAG/

Formula:
    inside = (high.shift(depth + 1) >= high.shift(depth)) & (low.shift(depth + 1) <=
    low.shift(depth))
    trigger = inside & (high >= high.shift(depth)) & (low <= low.shift(depth))

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: pgp_trigger=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Identify an inside candle engulfed by the current range. Read the current row before
    applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - depth (int): Depth in bars. Default is 1.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pgp_trigger.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    pgp_trigger:
        Event flag for trigger (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['pgp_trigger']] = bta.popgun_pattern(df['high'], df['low'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.popgun_pattern(depth=2, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("popgun_pattern", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(popgun_pattern)


if __name__ == "__main__":
    test()
