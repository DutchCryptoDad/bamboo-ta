"""Closed-bar absolute breadth index."""

import pandas as pd

from bamboo_ta.utils import apply_offset_and_fill, get_offset, resolve_fillna

from . import _core as core


def absolute_breadth_index(
    universe: pd.DataFrame,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Absolute difference between advancing and declining asset counts."""
    if not core.validate(universe):
        return None
    universe = core.panel(universe)
    result = core.net(universe).abs()
    offset = get_offset(offset)
    result = core.output(result, universe.index, "absolute_breadth_index", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


absolute_breadth_index.__doc__ = """
Name:
    Absolute Breadth Index

Description:
    Absolute difference between advancing and declining asset counts.

Sources:
    Cross-sectional advance, decline and return statistics.

Formula:
    result = net(universe).abs()

Availability:
    From the second observation with at least one comparable asset. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Large values indicate a broad directional move.

Parameters:
    - universe (pd.DataFrame): Point-in-time close panel, one column per asset.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: absolute_breadth_index on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    absolute_breadth_index:
        Large values indicate a broad directional move.

Examples:
    import bamboo_ta as bta
    # Synthetic panel for illustration. Use point-in-time constituent data.
    universe = df[['close', 'open']].copy()

    # Method 1: Direct call
    value = bta.absolute_breadth_index(universe)

    # Method 2: Customize the frame calculation
    alternate = df.bta.absolute_breadth_index(universe=universe, offset=1, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("absolute_breadth_index", universe=universe, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Do not project today’s membership backward. Supply missing values outside each membership
    interval.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(absolute_breadth_index)


if __name__ == "__main__":
    test()
