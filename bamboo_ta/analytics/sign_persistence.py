"""Closed-bar sign persistence."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def sign_persistence(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Fraction of adjacent changes continuing in the same nonzero direction."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    s = np.sign(close.diff())
    pairs = s * s.shift()
    result = core.flags(pairs > 0, pairs).rolling(length).mean()
    offset = get_offset(offset)
    result = core.output(result, close.index, "sign_persistence", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


sign_persistence.__doc__ = """
Name:
    Sign Persistence

Description:
    Fraction of adjacent changes continuing in the same nonzero direction.

Sources:
    Bamboo TA trailing variants of rescaled range, fluctuation, run and change statistics.

Formula:
    s = np.sign(close.diff())
    pairs = s * s.shift()
    result = flags(pairs > 0, pairs).rolling(length).mean()

Availability:
    Requires 22 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Higher fractions mean greater persistence. Flat changes do not count as rises.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: sign_persistence on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    sign_persistence:
        Higher fractions mean greater persistence. Flat changes do not count as rises.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.sign_persistence(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.sign_persistence(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("sign_persistence", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use the statistic as evidence of a change, then test on unseen periods.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(sign_persistence)


if __name__ == "__main__":
    test()
