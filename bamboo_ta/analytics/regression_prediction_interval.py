"""Closed-bar regression prediction interval."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def regression_prediction_interval(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Half-width of the next observation’s two-sided 95% Student prediction interval from a linear fit with n-2 degrees of freedom."""
    length = core.count(length, 3)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, lambda a: core.linear(a, "interval"))
    offset = get_offset(offset)
    result = core.output(result, close.index, "regression_prediction_interval", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


regression_prediction_interval.__doc__ = """
Name:
    Regression Prediction Interval

Description:
    Half-width of the next observation’s two-sided 95% Student prediction interval from a
    linear fit with n-2 degrees of freedom.

Sources:
    Least squares, rank statistics and robust regression on evenly spaced bars.

Formula:
    For t = 0,...,n-1 let s² = SSE/(n-2) and Sxx = sum((t-mean(t))²). Return t_0.975(n-2)
    times s times sqrt(1 + 1/n + (n-mean(t))²/Sxx).

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Assumes independent Gaussian residuals. Add or subtract the result from a one-step
    projection.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 3. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: regression_prediction_interval on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    regression_prediction_interval:
        Assumes independent Gaussian residuals. Add or subtract the result from a one-step
        projection.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.regression_prediction_interval(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.regression_prediction_interval(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("regression_prediction_interval", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The independent variable advances one unit per candle.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(regression_prediction_interval)


if __name__ == "__main__":
    test()
