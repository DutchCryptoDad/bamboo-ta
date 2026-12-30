"""Closed-bar price level age."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def price_level_age(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Bars since the most recent highest close in the trailing window."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, lambda a: np.argmax(a[:, ::-1], axis=1))
    offset = get_offset(offset)
    result = core.output(result, close.index, "price_level_age", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


price_level_age.__doc__ = """
Name:
    Price Level Age

Description:
    Bars since the most recent highest close in the trailing window.

Sources:
    Bamboo TA confirmed swing and price structure definitions.

Formula:
    result = windows(close, length, lambda a: np.argmax(a[:, ::-1], axis=1))

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Zero indicates a current window high.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: price_level_age on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    price_level_age:
        Zero indicates a current window high.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.price_level_age(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.price_level_age(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("price_level_age", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    A confirmed event belongs to the detection row, never to a past extreme.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(price_level_age)


if __name__ == "__main__":
    test()
