"""Closed-bar median hybrid filter."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def median_hybrid_filter(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Median of current price, trailing mean and trailing median."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    med = close.rolling(length).median()
    mean = close.rolling(length).mean()
    result = np.median(np.stack([med, mean, close]), axis=0)
    offset = get_offset(offset)
    result = core.output(result, close.index, "median_hybrid_filter", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


median_hybrid_filter.__doc__ = """
Name:
    Median Hybrid Filter

Description:
    Median of current price, trailing mean and trailing median.

Sources:
    Discrete-time causal filtering and state-space recursions.

Formula:
    med = close.rolling(length).median()
    mean = close.rolling(length).mean()
    result = np.median(np.stack([med, mean, close]), axis=0)

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Clips the current price to the interval between the two centers.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: median_hybrid_filter on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    median_hybrid_filter:
        Clips the current price to the interval between the two centers.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.median_hybrid_filter(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.median_hybrid_filter(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("median_hybrid_filter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Initialization matters. Preserve identical input history for replay.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(median_hybrid_filter)


if __name__ == "__main__":
    test()
