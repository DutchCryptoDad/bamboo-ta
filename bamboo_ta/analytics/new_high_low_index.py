"""Closed-bar new high low index."""

import pandas as pd

from bamboo_ta.utils import apply_offset_and_fill, get_offset, resolve_fillna

from . import _core as core


def new_high_low_index(
    universe: pd.DataFrame,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Percentage of fresh closing highs among strict new closing highs and lows relative to prior bars."""
    length = core.count(length, 2)
    if not core.validate(universe):
        return None
    universe = core.panel(universe)
    prior = universe.shift().rolling(length)
    highs = universe.gt(prior.max()).sum(axis=1)
    lows = universe.lt(prior.min()).sum(axis=1)
    result = 100 * core.ratio(highs, highs + lows)
    offset = get_offset(offset)
    result = core.output(result, universe.index, "new_high_low_index", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


new_high_low_index.__doc__ = """
Name:
    New High Low Index

Description:
    Percentage of fresh closing highs among strict new closing highs and lows relative to
    prior bars.

Sources:
    Cross-sectional advance, decline and return statistics.

Formula:
    prior = universe.shift().rolling(length)
    highs = universe.gt(prior.max()).sum(axis=1)
    lows = universe.lt(prior.min()).sum(axis=1)
    result = 100 * ratio(highs, highs + lows)

Availability:
    Requires 21 rows by default and at least one new extreme. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Above 50 means more highs than lows.

Parameters:
    - universe (pd.DataFrame): Point-in-time close panel, one column per asset.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: new_high_low_index on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    new_high_low_index:
        Above 50 means more highs than lows.

Examples:
    import bamboo_ta as bta
    # Synthetic panel for illustration. Use point-in-time constituent data.
    universe = df[['close', 'open']].copy()

    # Method 1: Direct call
    value = bta.new_high_low_index(universe)

    # Method 2: Customize the frame calculation
    alternate = df.bta.new_high_low_index(universe=universe, length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("new_high_low_index", universe=universe, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Do not project today’s membership backward. Supply missing values outside each membership
    interval.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(new_high_low_index)


if __name__ == "__main__":
    test()
