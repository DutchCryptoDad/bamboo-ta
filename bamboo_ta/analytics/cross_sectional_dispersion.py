"""Closed-bar cross sectional dispersion."""

import pandas as pd

from bamboo_ta.utils import apply_offset_and_fill, get_offset, resolve_fillna

from . import _core as core


def cross_sectional_dispersion(
    universe: pd.DataFrame,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Sample standard deviation of aligned simple returns across eligible assets."""
    if not core.validate(universe):
        return None
    universe = core.panel(universe)
    result = core.ret(universe).std(axis=1)
    offset = get_offset(offset)
    result = core.output(result, universe.index, "cross_sectional_dispersion", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


cross_sectional_dispersion.__doc__ = """
Name:
    Cross Sectional Dispersion

Description:
    Sample standard deviation of aligned simple returns across eligible assets.

Sources:
    Cross-sectional advance, decline and return statistics.

Formula:
    result = ret(universe).std(axis=1)

Availability:
    Requires at least two valid returns on a row. Read at the current close. Undefined ratios
    remain missing before optional filling.

Interpretation:
    A high reading signals cross-sectional dispersion.

Parameters:
    - universe (pd.DataFrame): Point-in-time close panel, one column per asset.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: cross_sectional_dispersion on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    cross_sectional_dispersion:
        A high reading signals cross-sectional dispersion.

Examples:
    import bamboo_ta as bta
    # Synthetic panel for illustration. Use point-in-time constituent data.
    universe = df[['close', 'open']].copy()

    # Method 1: Direct call
    value = bta.cross_sectional_dispersion(universe)

    # Method 2: Customize the frame calculation
    alternate = df.bta.cross_sectional_dispersion(universe=universe, offset=1, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("cross_sectional_dispersion", universe=universe, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Do not project today’s membership backward. Supply missing values outside each membership
    interval.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(cross_sectional_dispersion)


if __name__ == "__main__":
    test()
