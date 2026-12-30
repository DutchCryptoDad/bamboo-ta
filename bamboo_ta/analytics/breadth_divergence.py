"""Closed-bar breadth divergence."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import apply_offset_and_fill, get_offset, resolve_fillna

from . import _core as core


def breadth_divergence(
    universe: pd.DataFrame,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Compare the signs of summed equal-weight returns and summed net advances."""
    length = core.count(length, 2)
    if not core.validate(universe):
        return None
    universe = core.panel(universe)
    returns = core.ret(universe)
    net = core.net(universe)
    direction = returns.mean(axis=1).rolling(length).sum()
    participation = net.rolling(length).sum()
    result = (
        ((np.sign(direction) - np.sign(participation)) / 2)
        .where(direction * participation < 0, 0.0)
        .where(participation.notna() & direction.notna())
    )
    offset = get_offset(offset)
    result = core.output(result, universe.index, "breadth_divergence", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


breadth_divergence.__doc__ = """
Name:
    Breadth Divergence

Description:
    Compare the signs of summed equal-weight returns and summed net advances.

Sources:
    Cross-sectional advance, decline and return statistics.

Formula:
    returns = ret(universe)
    net = net(universe)
    direction = returns.mean(axis=1).rolling(length).sum()
    participation = net.rolling(length).sum()
    result = ((np.sign(direction) - np.sign(participation)) / 2).where(direction * participation < 0, 0.0).where(participation.notna() & direction.notna())

Availability:
    Requires 21 rows by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    One indicates rising prices despite net declines. Minus one is the converse. Zero
    indicates no disagreement.

Parameters:
    - universe (pd.DataFrame): Point-in-time close panel, one column per asset.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: breadth_divergence on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    breadth_divergence:
        One indicates rising prices despite net declines. Minus one is the converse. Zero
        indicates no disagreement.

Examples:
    import bamboo_ta as bta
    # Synthetic panel for illustration. Use point-in-time constituent data.
    universe = df[['close', 'open']].copy()

    # Method 1: Direct call
    value = bta.breadth_divergence(universe)

    # Method 2: Customize the frame calculation
    alternate = df.bta.breadth_divergence(universe=universe, length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("breadth_divergence", universe=universe, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Do not project today’s membership backward. Supply missing values outside each membership
    interval.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(breadth_divergence)


if __name__ == "__main__":
    test()
