"""Closed-bar momentum breadth by horizon."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def momentum_breadth_by_horizon(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Fraction of positive moves over one, half-window and full-window horizons."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = (
        sum(core.flags(close > close.shift(k), close.diff(k)) for k in (1, length // 2, length)) / 3
    )
    offset = get_offset(offset)
    result = core.output(result, close.index, "momentum_breadth_by_horizon", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


momentum_breadth_by_horizon.__doc__ = """
Name:
    Momentum Breadth By Horizon

Description:
    Fraction of positive moves over one, half-window and full-window horizons.

Sources:
    Bamboo TA price-path and benchmark-relative momentum definitions.

Formula:
    result = sum((flags(close > close.shift(k), close.diff(k)) for k in (1, length // 2, length))) / 3

Availability:
    Requires 21 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    One means all three horizons advanced.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: momentum_breadth_by_horizon on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    momentum_breadth_by_horizon:
        One means all three horizons advanced.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.momentum_breadth_by_horizon(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.momentum_breadth_by_horizon(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("momentum_breadth_by_horizon", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use matching timestamps and units when comparing momentum across markets.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(momentum_breadth_by_horizon)


if __name__ == "__main__":
    test()
