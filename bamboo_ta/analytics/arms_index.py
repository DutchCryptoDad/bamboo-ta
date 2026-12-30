"""Closed-bar arms index."""

import pandas as pd

from bamboo_ta.utils import apply_offset_and_fill, get_offset, resolve_fillna

from . import _core as core


def arms_index(
    universe: pd.DataFrame,
    universe_volume: pd.DataFrame,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """TRIN equals the advance/decline count ratio divided by the corresponding volume ratio."""
    if not core.validate(universe, universe_volume):
        return None
    universe = core.panel(universe)
    universe_volume = core.panel(universe_volume)
    if not universe.columns.equals(universe_volume.columns):
        raise ValueError("Universe and volume columns must match")
    delta = universe.diff().where(universe_volume >= 0)
    up, down = delta.gt(0), delta.lt(0)
    a, d = up.sum(axis=1), down.sum(axis=1)
    av = universe_volume.where(up).sum(axis=1)
    dv = universe_volume.where(down).sum(axis=1)
    result = core.ratio(a * dv, d * av).where(dv > 0)
    offset = get_offset(offset)
    result = core.output(result, universe.index, "arms_index", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


arms_index.__doc__ = """
Name:
    Arms Index (TRIN)

Description:
    TRIN equals the advance/decline count ratio divided by the corresponding volume ratio.

Sources:
    Cross-sectional advance, decline and return statistics.

Formula:
    delta = universe.diff().where(universe_volume >= 0)
    up, down = (delta.gt(0), delta.lt(0))
    a, d = (up.sum(axis=1), down.sum(axis=1))
    av = universe_volume.where(up).sum(axis=1)
    dv = universe_volume.where(down).sum(axis=1)
    result = ratio(a * dv, d * av).where(dv > 0)

Availability:
    From the second row with positive activity on both sides. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Above one means higher average volume in decliners.

Parameters:
    - universe (pd.DataFrame): Point-in-time close panel, one column per asset.
    - universe_volume (pd.DataFrame): Traded quantities with the same asset columns.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: arms_index on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    arms_index:
        Above one means higher average volume in decliners.

Examples:
    import bamboo_ta as bta
    # Synthetic panel for illustration. Use point-in-time constituent data.
    universe = df[['close', 'open']].copy()
    universe_volume = universe.mul(0).add(df['volume'], axis=0)

    # Method 1: Direct call
    value = bta.arms_index(universe, universe_volume)

    # Method 2: Customize the frame calculation
    alternate = df.bta.arms_index(universe=universe, universe_volume=universe_volume, offset=1, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("arms_index", universe=universe, universe_volume=universe_volume, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Do not project today’s membership backward. Supply missing values outside each membership
    interval.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(arms_index)


if __name__ == "__main__":
    test()
