"""Closed-bar mcclellan summation index."""

import pandas as pd

from bamboo_ta.utils import apply_offset_and_fill, get_offset, resolve_fillna

from . import _core as core


def mcclellan_summation_index(
    universe: pd.DataFrame,
    length: int = 19,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Cumulative sum of the difference between EMAs of raw net advances with spans length and twice length plus one."""
    length = core.count(length, 2)
    if not core.validate(universe):
        return None
    universe = core.panel(universe)
    net = core.net(universe)
    fast = net.ewm(span=length, adjust=False).mean()
    slow = net.ewm(span=2 * length + 1, adjust=False).mean()
    result = (fast - slow).where(net.notna()).cumsum()
    offset = get_offset(offset)
    result = core.output(result, universe.index, "mcclellan_summation_index", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


mcclellan_summation_index.__doc__ = """
Name:
    Mcclellan Summation Index

Description:
    Cumulative sum of the difference between EMAs of raw net advances with spans length and
    twice length plus one.

Sources:
    Cross-sectional advance, decline and return statistics.

Formula:
    net = net(universe)
    fast = net.ewm(span=length, adjust=False).mean()
    slow = net.ewm(span=2 * length + 1, adjust=False).mean()
    result = (fast - slow).where(net.notna()).cumsum()

Availability:
    Both EMAs seed at the first valid net advance count on or after row two. Read at the
    current close. Undefined ratios remain missing before optional filling.

Interpretation:
    Positive values reflect accumulated breadth strength.

Parameters:
    - universe (pd.DataFrame): Point-in-time close panel, one column per asset.
    - length (int): Smoothing span or filter period in bars. Minimum 2. Default is 19.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: mcclellan_summation_index on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    mcclellan_summation_index:
        Positive values reflect accumulated breadth strength.

Examples:
    import bamboo_ta as bta
    # Synthetic panel for illustration. Use point-in-time constituent data.
    universe = df[['close', 'open']].copy()

    # Method 1: Direct call
    value = bta.mcclellan_summation_index(universe)

    # Method 2: Customize the frame calculation
    alternate = df.bta.mcclellan_summation_index(universe=universe, length=21, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("mcclellan_summation_index", universe=universe, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Do not project today’s membership backward. Supply missing values outside each membership
    interval.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(mcclellan_summation_index)


if __name__ == "__main__":
    test()
