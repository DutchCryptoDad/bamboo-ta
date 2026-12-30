"""Closed-bar robust zscore."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def robust_zscore(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Use 1.4826 times the median absolute deviation as a robust scale. Standardize the latest value."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    center = close.rolling(length).median()
    scale = 1.4826 * core.windows(close, length, core.mad)
    result = core.ratio(close - center, scale)
    offset = get_offset(offset)
    result = core.output(result, close.index, "robust_zscore", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


robust_zscore.__doc__ = """
Name:
    Robust Zscore

Description:
    Use 1.4826 times the median absolute deviation as a robust scale. Standardize the latest
    value.

Sources:
    Finite-sample robust statistics and empirical distribution definitions.

Formula:
    center = close.rolling(length).median()
    scale = 1.4826 * windows(close, length, mad)
    result = ratio(close - center, scale)

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Read in approximate standard deviations.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: robust_zscore on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    robust_zscore:
        Read in approximate standard deviations.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.robust_zscore(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.robust_zscore(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("robust_zscore", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Window statistics weight observations equally unless specified.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(robust_zscore)


if __name__ == "__main__":
    test()
