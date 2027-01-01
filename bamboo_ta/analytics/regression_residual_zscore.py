"""Closed-bar regression residual zscore."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def regression_residual_zscore(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Last residual divided by regression residual standard error."""
    length = core.count(length, 3)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, lambda a: core.linear(a, "residual"))
    offset = get_offset(offset)
    result = core.output(result, close.index, "regression_residual_zscore", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


regression_residual_zscore.__doc__ = """
Name:
    Regression Residual Zscore

Description:
    Last residual divided by regression residual standard error.

Sources:
    Least squares, rank statistics and robust regression on evenly spaced bars.

Formula:
    result = windows(close, length, lambda a: linear(a, 'residual'))

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Extreme deviations suggest a poor local fit.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 3. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: regression_residual_zscore on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    regression_residual_zscore:
        Extreme deviations suggest a poor local fit.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.regression_residual_zscore(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.regression_residual_zscore(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("regression_residual_zscore", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The independent variable advances one unit per candle.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(regression_residual_zscore)


if __name__ == "__main__":
    test()
