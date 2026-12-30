"""Closed-bar turnover velocity."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def turnover_velocity(
    volume: pd.Series,
    length: int = 20,
    float_shares: float = 1000000.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Quantity traded over the window divided by a fixed circulating supply."""
    length = core.count(length, 2)
    core.number(float_shares, "float_shares", False)
    if any(verify_series(value, 1) is None for value in (volume,)):
        return None
    if not core.validate(volume):
        return None
    volume = core.clean(volume)
    result = volume.rolling(length).sum() / float_shares
    offset = get_offset(offset)
    result = core.output(result, volume.index, "turnover_velocity", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


turnover_velocity.__doc__ = """
Name:
    Turnover Velocity

Description:
    Quantity traded over the window divided by a fixed circulating supply.

Sources:
    OHLCV liquidity estimators using bar-level observations.

Formula:
    result = volume.rolling(length).sum() / float_shares

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    A ratio of one represents turnover equal to the full input supply. Replace the
    illustrative supply.

Parameters:
    - volume (pd.Series): Traded quantity.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - float_shares (float): Known circulating units throughout the sample. Default is 1000000.0.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: turnover_velocity on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    turnover_velocity:
        A ratio of one represents turnover equal to the full input supply. Replace the
        illustrative supply.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.turnover_velocity(df['volume'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.turnover_velocity(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("turnover_velocity", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Prices and reported volumes are proxies for execution conditions.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(turnover_velocity)


if __name__ == "__main__":
    test()
