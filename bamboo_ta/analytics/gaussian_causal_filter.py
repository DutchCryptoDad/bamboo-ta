"""Closed-bar gaussian causal filter."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def gaussian_causal_filter(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Gaussian trailing mean with standard deviation length/3."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    weights = np.exp(-0.5 * (np.arange(length)[::-1] / (length / 3)) ** 2)
    result = core.windows(close, length, lambda a: a @ weights / weights.sum())
    offset = get_offset(offset)
    result = core.output(result, close.index, "gaussian_causal_filter", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


gaussian_causal_filter.__doc__ = """
Name:
    Gaussian Causal Filter

Description:
    Gaussian trailing mean with standard deviation length/3.

Sources:
    Discrete-time causal filtering and state-space recursions.

Formula:
    weights = np.exp(-0.5 * (np.arange(length)[::-1] / (length / 3)) ** 2)
    result = windows(close, length, lambda a: a @ weights / weights.sum())

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Recent prices receive higher weights.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Smoothing span or filter period in bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: gaussian_causal_filter on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    gaussian_causal_filter:
        Recent prices receive higher weights.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.gaussian_causal_filter(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.gaussian_causal_filter(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("gaussian_causal_filter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Initialization matters. Preserve identical input history for replay.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(gaussian_causal_filter)


if __name__ == "__main__":
    test()
