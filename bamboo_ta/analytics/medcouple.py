"""Closed-bar medcouple."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def medcouple(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Median of (upper + lower)/(upper - lower) for median-centered pairs straddling zero, with rank handling for ties."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, lambda a: np.array([core.medcouple(row) for row in a]))
    offset = get_offset(offset)
    result = core.output(result, close.index, "medcouple", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


medcouple.__doc__ = """
Name:
    Medcouple

Description:
    Median of (upper + lower)/(upper - lower) for median-centered pairs straddling zero, with
    rank handling for ties.

Sources:
    Brys, Hubert and Struyf medcouple kernel.

Formula:
    Center by the median. Take the median of (upper + lower)/(upper - lower) across all pairs
    straddling zero. For t tied medians use sign(i + j - t - 1) on the tied block, with one-
    based ranks.

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Positive values indicate right asymmetry.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: medcouple on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    medcouple:
        Positive values indicate right asymmetry.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.medcouple(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.medcouple(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("medcouple", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Window statistics weight observations equally unless specified.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(medcouple)


if __name__ == "__main__":
    test()
