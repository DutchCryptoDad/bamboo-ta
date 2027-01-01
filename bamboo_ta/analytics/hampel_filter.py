"""Closed-bar hampel filter."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def hampel_filter(
    close: pd.Series,
    length: int = 20,
    limit: float = 3.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Use 1.4826 times the median absolute deviation as a robust scale. Replace extreme values with the trailing median."""
    length = core.count(length, 2)
    core.number(limit, "limit", False)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    center = close.rolling(length).median()
    scale = 1.4826 * core.windows(close, length, core.mad)
    result = close.mask((close - center).abs() > limit * scale, center).where(scale.notna())
    offset = get_offset(offset)
    result = core.output(result, close.index, "hampel_filter", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


hampel_filter.__doc__ = """
Name:
    Hampel Filter

Description:
    Use 1.4826 times the median absolute deviation as a robust scale. Replace extreme values
    with the trailing median.

Sources:
    Finite-sample robust statistics and empirical distribution definitions.

Formula:
    center = close.rolling(length).median()
    scale = 1.4826 * windows(close, length, mad)
    result = close.mask((close - center).abs() > limit * scale, center).where(scale.notna())

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    An isolated jump in a flat series is replaced even if scale is zero.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - limit (float): Positive multiplier of the robust scale. Default is 3.0.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: hampel_filter on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    hampel_filter:
        An isolated jump in a flat series is replaced even if scale is zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.hampel_filter(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.hampel_filter(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hampel_filter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Window statistics weight observations equally unless specified.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(hampel_filter)


if __name__ == "__main__":
    test()
