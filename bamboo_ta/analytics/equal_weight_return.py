"""Closed-bar equal weight return."""

import pandas as pd

from bamboo_ta.utils import apply_offset_and_fill, get_offset, resolve_fillna

from . import _core as core


def equal_weight_return(
    universe: pd.DataFrame,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Mean simple return of assets with a valid return on the current bar."""
    if not core.validate(universe):
        return None
    universe = core.panel(universe)
    result = core.ret(universe).mean(axis=1)
    offset = get_offset(offset)
    result = core.output(result, universe.index, "equal_weight_return", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


equal_weight_return.__doc__ = """
Name:
    Equal Weight Return

Description:
    Mean simple return of assets with a valid return on the current bar.

Sources:
    Cross-sectional advance, decline and return statistics.

Formula:
    result = ret(universe).mean(axis=1)

Availability:
    From the second row with comparable assets. Read at the current close. Undefined ratios
    remain missing before optional filling.

Interpretation:
    Realized equal-weight return, conditional on observed returns.

Parameters:
    - universe (pd.DataFrame): Point-in-time close panel, one column per asset.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: equal_weight_return on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    equal_weight_return:
        Realized equal-weight return, conditional on observed returns.

Examples:
    import bamboo_ta as bta
    # Synthetic panel for illustration. Use point-in-time constituent data.
    universe = df[['close', 'open']].copy()

    # Method 1: Direct call
    value = bta.equal_weight_return(universe)

    # Method 2: Customize the frame calculation
    alternate = df.bta.equal_weight_return(universe=universe, offset=1, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("equal_weight_return", universe=universe, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Do not project today’s membership backward. Supply missing values outside each membership
    interval.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(equal_weight_return)


if __name__ == "__main__":
    test()
