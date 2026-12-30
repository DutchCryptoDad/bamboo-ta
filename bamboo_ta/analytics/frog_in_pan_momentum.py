"""Closed-bar frog in pan momentum."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def frog_in_pan_momentum(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Sign of total price change times negative minus positive fractions of daily moves."""
    length = core.count(length, 5)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    r = core.ret(close)
    result = -np.sign(close.diff(length)) * np.sign(r).rolling(length).mean()
    offset = get_offset(offset)
    result = core.output(result, close.index, "frog_in_pan_momentum", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


frog_in_pan_momentum.__doc__ = """
Name:
    Frog In Pan Momentum

Description:
    Sign of total price change times negative minus positive fractions of daily moves.

Sources:
    Bamboo TA price-path and benchmark-relative momentum definitions.

Formula:
    r = ret(close)
    result = -np.sign(close.diff(length)) * np.sign(r).rolling(length).mean()

Availability:
    Requires 21 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Lower values reflect more gradual moves in the net direction.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 5. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: frog_in_pan_momentum on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    frog_in_pan_momentum:
        Lower values reflect more gradual moves in the net direction.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.frog_in_pan_momentum(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.frog_in_pan_momentum(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("frog_in_pan_momentum", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use matching timestamps and units when comparing momentum across markets.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(frog_in_pan_momentum)


if __name__ == "__main__":
    test()
