"""Closed-bar rolling ar1 coefficient."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def rolling_ar1_coefficient(
    close: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Least squares coefficient on lag-one price with intercept."""
    length = core.count(length, 4)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, lambda a: core.ar(a, "phi"))
    offset = get_offset(offset)
    result = core.output(result, close.index, "rolling_ar1_coefficient", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


rolling_ar1_coefficient.__doc__ = """
Name:
    Rolling AR(1) Coefficient

Description:
    Least squares coefficient on lag-one price with intercept.

Sources:
    Autoregressive models and trailing excursion statistics.

Formula:
    result = windows(close, length, lambda a: ar(a, 'phi'))

Availability:
    The first complete window ends at bar 30 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    A slope near one indicates high persistence.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 4. Default is 30.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: rolling_ar1_coefficient on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    rolling_ar1_coefficient:
        A slope near one indicates high persistence.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.rolling_ar1_coefficient(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.rolling_ar1_coefficient(length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rolling_ar1_coefficient", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    A fitted mean-reversion model can become invalid after a structural break.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rolling_ar1_coefficient)


if __name__ == "__main__":
    test()
