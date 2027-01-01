"""Closed-bar trend line violations."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def trend_line_violations(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Count residuals outside twice the fitted residual standard error."""
    length = core.count(length, 3)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, lambda a: core.linear(a, "violations"))
    offset = get_offset(offset)
    result = core.output(result, close.index, "trend_line_violations", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


trend_line_violations.__doc__ = """
Name:
    Trend Line Violations

Description:
    Count residuals outside twice the fitted residual standard error.

Sources:
    Least squares, rank statistics and robust regression on evenly spaced bars.

Formula:
    result = windows(close, length, lambda a: linear(a, 'violations'))

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    High counts flag atypical departures from a straight trend.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 3. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: trend_line_violations on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    trend_line_violations:
        High counts flag atypical departures from a straight trend.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.trend_line_violations(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.trend_line_violations(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("trend_line_violations", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The independent variable advances one unit per candle.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(trend_line_violations)


if __name__ == "__main__":
    test()
