"""Closed-bar percent above average."""

import pandas as pd

from bamboo_ta.utils import apply_offset_and_fill, get_offset, resolve_fillna

from . import _core as core


def percent_above_average(
    universe: pd.DataFrame,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Percentage of eligible assets above their trailing mean."""
    length = core.count(length, 2)
    if not core.validate(universe):
        return None
    universe = core.panel(universe)
    mean = universe.rolling(length).mean()
    result = 100 * core.ratio(universe.gt(mean).sum(axis=1), mean.count(axis=1))
    offset = get_offset(offset)
    result = core.output(result, universe.index, "percent_above_average", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


percent_above_average.__doc__ = """
Name:
    Percent Above Average

Description:
    Percentage of eligible assets above their trailing mean.

Sources:
    Cross-sectional advance, decline and return statistics.

Formula:
    mean = universe.rolling(length).mean()
    result = 100 * ratio(universe.gt(mean).sum(axis=1), mean.count(axis=1))

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Higher values indicate broader participation.

Parameters:
    - universe (pd.DataFrame): Point-in-time close panel, one column per asset.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: percent_above_average on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    percent_above_average:
        Higher values indicate broader participation.

Examples:
    import bamboo_ta as bta
    # Synthetic panel for illustration. Use point-in-time constituent data.
    universe = df[['close', 'open']].copy()

    # Method 1: Direct call
    value = bta.percent_above_average(universe)

    # Method 2: Customize the frame calculation
    alternate = df.bta.percent_above_average(universe=universe, length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("percent_above_average", universe=universe, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Do not project today’s membership backward. Supply missing values outside each membership
    interval.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(percent_above_average)


if __name__ == "__main__":
    test()
