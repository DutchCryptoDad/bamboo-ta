"""Closed-bar range rotation factor."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def range_rotation_factor(
    high: pd.Series,
    low: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Sum high and low direction scores with ties weighted zero."""
    length = core.count(length, 2)
    if any(
        verify_series(value, 1) is None
        for value in (
            high,
            low,
        )
    ):
        return None
    if not core.validate(high, low):
        return None
    high = core.clean(high)
    low = core.clean(low)
    result = (np.sign(high.diff()) + np.sign(low.diff())).rolling(length).sum()
    offset = get_offset(offset)
    result = core.output(result, high.index, "range_rotation_factor", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


range_rotation_factor.__doc__ = """
Name:
    Range Rotation Factor

Description:
    Sum high and low direction scores with ties weighted zero.

Sources:
    Bamboo TA confirmed swing and price structure definitions.

Formula:
    result = (np.sign(high.diff()) + np.sign(low.diff())).rolling(length).sum()

Availability:
    Requires 21 bars by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Positive values favor upward range rotation.

Parameters:
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: range_rotation_factor on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    range_rotation_factor:
        Positive values favor upward range rotation.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.range_rotation_factor(df['high'], df['low'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.range_rotation_factor(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("range_rotation_factor", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    A confirmed event belongs to the detection row, never to a past extreme.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(range_rotation_factor)


if __name__ == "__main__":
    test()
