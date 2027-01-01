"""Closed-bar support touch count."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def support_touch_count(
    low: pd.Series,
    length: int = 20,
    tolerance: float = 0.005,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Count lows within a fractional distance above the window minimum."""
    length = core.count(length, 2)
    core.number(tolerance, "tolerance", False)
    if any(verify_series(value, 1) is None for value in (low,)):
        return None
    if not core.validate(low):
        return None
    low = core.clean(low)
    result = core.windows(
        low, length, lambda a: np.sum(a <= a.min(axis=1, keepdims=True) * (1 + tolerance), axis=1)
    )
    offset = get_offset(offset)
    result = core.output(result, low.index, "support_touch_count", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


support_touch_count.__doc__ = """
Name:
    Support Touch Count

Description:
    Count lows within a fractional distance above the window minimum.

Sources:
    Bamboo TA confirmed swing and price structure definitions.

Formula:
    result = windows(low, length, lambda a: np.sum(a <= a.min(axis=1, keepdims=True) * (1 + tolerance), axis=1))

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Higher counts imply repeated contact, including consecutive bars.

Parameters:
    - low (pd.Series): Low prices.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - tolerance (float): Positive distance as a fraction of support. Default is 0.005.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: support_touch_count on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    support_touch_count:
        Higher counts imply repeated contact, including consecutive bars.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.support_touch_count(df['low'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.support_touch_count(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("support_touch_count", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    A confirmed event belongs to the detection row, never to a past extreme.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(support_touch_count)


if __name__ == "__main__":
    test()
