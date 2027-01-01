"""Closed-bar stationary spread test."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def stationary_spread_test(
    close: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Dickey-Fuller t statistic for unit slope with intercept and no augmented lags."""
    length = core.count(length, 5)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, lambda a: core.ar(a, "adf"))
    offset = get_offset(offset)
    result = core.output(result, close.index, "stationary_spread_test", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


stationary_spread_test.__doc__ = """
Name:
    Stationary Spread Test

Description:
    Dickey-Fuller t statistic for unit slope with intercept and no augmented lags.

Sources:
    Dickey and Fuller unit root regression with a constant.

Formula:
    Fit y[t] = a + phi y[t-1] + error. Return (phi-1)/SE(phi), using length-3 residual degrees
    of freedom.

Availability:
    The first complete window ends at bar 30 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    More negative values favor mean reversion. Use appropriate unit-root critical values.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 5. Default is 30.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: stationary_spread_test on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    stationary_spread_test:
        More negative values favor mean reversion. Use appropriate unit-root critical values.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.stationary_spread_test(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.stationary_spread_test(length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("stationary_spread_test", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    A fitted mean-reversion model can become invalid after a structural break.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(stationary_spread_test)


if __name__ == "__main__":
    test()
