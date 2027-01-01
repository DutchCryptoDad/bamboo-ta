"""Closed-bar engle granger test."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def engle_granger_test(
    close: pd.Series,
    benchmark: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Engle-Granger first-stage price regression with intercept and a no-intercept Dickey-Fuller t test of the residuals with zero augmentation lags."""
    length = core.count(length, 6)
    if any(
        verify_series(value, 1) is None
        for value in (
            close,
            benchmark,
        )
    ):
        return None
    if not core.validate(close, benchmark):
        return None
    close = core.clean(close)
    benchmark = core.clean(benchmark)
    result = core.windows(close, length, core.engle_granger, benchmark)
    offset = get_offset(offset)
    result = core.output(result, close.index, "engle_granger_test", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


engle_granger_test.__doc__ = """
Name:
    Engle-Granger Test

Description:
    Engle-Granger first-stage price regression with intercept and a no-intercept Dickey-Fuller
    t test of the residuals with zero augmentation lags.

Sources:
    Engle and Granger two-stage residual unit root approach.

Formula:
    Fit close = a + b benchmark + e. Regress differences of e on lagged e alone. Return the
    second-stage slope divided by its OLS standard error with length-2 residual degrees of
    freedom.

Availability:
    The first complete window ends at bar 30 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    More negative favors cointegration. Use residual cointegration critical values. Exact
    collinearity is undefined.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - benchmark (pd.Series): Second aligned price series.
    - length (int): Trailing bars. Minimum 6. Default is 30.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: engle_granger_test on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    engle_granger_test:
        More negative favors cointegration. Use residual cointegration critical values. Exact
        collinearity is undefined.

Examples:
    import bamboo_ta as bta
    # Illustration only. Substitute the second asset's aligned closes.
    benchmark = df['open']

    # Method 1: Direct call
    value = bta.engle_granger_test(df['close'], benchmark)

    # Method 2: Customize the frame calculation
    alternate = df.bta.engle_granger_test(benchmark=benchmark, length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("engle_granger_test", benchmark=benchmark, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Estimate levels only on synchronized, consistently adjusted series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(engle_granger_test)


if __name__ == "__main__":
    test()
