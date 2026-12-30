"""Closed-bar momentum turnover."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def momentum_turnover(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Fraction of steps at which return sign changes, counting zero as a state."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    r = core.ret(close)
    result = core.flags(np.sign(r) != np.sign(r.shift()), r + r.shift()).rolling(length).mean()
    offset = get_offset(offset)
    result = core.output(result, close.index, "momentum_turnover", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


momentum_turnover.__doc__ = """
Name:
    Momentum Turnover

Description:
    Fraction of steps at which return sign changes, counting zero as a state.

Sources:
    Bamboo TA price-path and benchmark-relative momentum definitions.

Formula:
    r = ret(close)
    result = flags(np.sign(r) != np.sign(r.shift()), r + r.shift()).rolling(length).mean()

Availability:
    Requires 22 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Large values indicate frequent changes of direction.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: momentum_turnover on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    momentum_turnover:
        Large values indicate frequent changes of direction.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.momentum_turnover(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.momentum_turnover(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("momentum_turnover", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use matching timestamps and units when comparing momentum across markets.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(momentum_turnover)


if __name__ == "__main__":
    test()
