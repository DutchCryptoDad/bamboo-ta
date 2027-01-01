"""Closed-bar breadth thrust."""

import pandas as pd

from bamboo_ta.utils import apply_offset_and_fill, get_offset, resolve_fillna

from . import _core as core


def breadth_thrust(
    universe: pd.DataFrame,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """EMA of the fraction advancing among assets with nonzero price changes."""
    length = core.count(length, 2)
    if not core.validate(universe):
        return None
    universe = core.panel(universe)
    up, down = core.participation(universe)
    fraction = core.ratio(up, up + down)
    result = fraction.ewm(span=length, adjust=False).mean().where(fraction.notna())
    offset = get_offset(offset)
    result = core.output(result, universe.index, "breadth_thrust", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


breadth_thrust.__doc__ = """
Name:
    Breadth Thrust

Description:
    EMA of the fraction advancing among assets with nonzero price changes.

Sources:
    Cross-sectional advance, decline and return statistics.

Formula:
    up, down = participation(universe)
    fraction = ratio(up, up + down)
    result = fraction.ewm(span=length, adjust=False).mean().where(fraction.notna())

Availability:
    EMA seeds at the first valid fraction, no earlier than the second row. Read at the current
    close. Undefined ratios remain missing before optional filling.

Interpretation:
    Breadth thrust level in the unit interval.

Parameters:
    - universe (pd.DataFrame): Point-in-time close panel, one column per asset.
    - length (int): Smoothing span or filter period in bars. Minimum 2. Default is 10.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: breadth_thrust on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    breadth_thrust:
        Breadth thrust level in the unit interval.

Examples:
    import bamboo_ta as bta
    # Synthetic panel for illustration. Use point-in-time constituent data.
    universe = df[['close', 'open']].copy()

    # Method 1: Direct call
    value = bta.breadth_thrust(universe)

    # Method 2: Customize the frame calculation
    alternate = df.bta.breadth_thrust(universe=universe, length=12, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("breadth_thrust", universe=universe, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Do not project today’s membership backward. Supply missing values outside each membership
    interval.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(breadth_thrust)


if __name__ == "__main__":
    test()
