"""Closed-bar rolling cointegration residual."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def rolling_cointegration_residual(
    close: pd.Series,
    benchmark: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Current asset price minus fitted price from a trailing linear regression with intercept."""
    length = core.count(length, 2)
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
    result = core.windows(close, length, lambda x, y: core.ols(x, y)[1][:, -1], benchmark)
    offset = get_offset(offset)
    result = core.output(result, close.index, "rolling_cointegration_residual", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


rolling_cointegration_residual.__doc__ = """
Name:
    Rolling Cointegration Residual

Description:
    Current asset price minus fitted price from a trailing linear regression with intercept.

Sources:
    Two-price spreads and least-squares hedge statistics.

Formula:
    result = windows(close, length, lambda x, y: ols(x, y)[1][:, -1], benchmark)

Availability:
    The first complete window ends at bar 30 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Raw residual in asset price units. Stationarity needs separate testing.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - benchmark (pd.Series): Second aligned price series.
    - length (int): Trailing bars. Minimum 2. Default is 30.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: rolling_cointegration_residual on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    rolling_cointegration_residual:
        Raw residual in asset price units. Stationarity needs separate testing.

Examples:
    import bamboo_ta as bta
    # Illustration only. Substitute the second asset's aligned closes.
    benchmark = df['open']

    # Method 1: Direct call
    value = bta.rolling_cointegration_residual(df['close'], benchmark)

    # Method 2: Customize the frame calculation
    alternate = df.bta.rolling_cointegration_residual(benchmark=benchmark, length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rolling_cointegration_residual", benchmark=benchmark, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Estimate levels only on synchronized, consistently adjusted series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rolling_cointegration_residual)


if __name__ == "__main__":
    test()
