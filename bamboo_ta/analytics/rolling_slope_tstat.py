"""Closed-bar rolling slope tstat."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def rolling_slope_tstat(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """OLS slope divided by its classical standard error."""
    length = core.count(length, 3)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, lambda a: core.linear(a, "slope"))
    offset = get_offset(offset)
    result = core.output(result, close.index, "rolling_slope_tstat", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


rolling_slope_tstat.__doc__ = """
Name:
    Rolling Slope Tstat

Description:
    OLS slope divided by its classical standard error.

Sources:
    Least squares, rank statistics and robust regression on evenly spaced bars.

Formula:
    OLS slope times sqrt(sum((t-mean(t))²)) divided by sqrt(SSE/(n-2)). Perfect fits with no
    measurable residual variance are undefined.

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Signed t statistic under independent equal-variance errors.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 3. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: rolling_slope_tstat on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    rolling_slope_tstat:
        Signed t statistic under independent equal-variance errors.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.rolling_slope_tstat(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.rolling_slope_tstat(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rolling_slope_tstat", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The independent variable advances one unit per candle.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rolling_slope_tstat)


if __name__ == "__main__":
    test()
