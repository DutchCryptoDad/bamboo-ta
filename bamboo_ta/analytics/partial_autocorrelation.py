"""Closed-bar partial autocorrelation."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def partial_autocorrelation(
    close: pd.Series,
    length: int = 32,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Lag-two partial correlation after regressing endpoints on the intervening price."""
    length = core.count(length, 4)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(
        close,
        length,
        lambda a: core.corr(core.ols(a[:, 2:], a[:, 1:-1])[1], core.ols(a[:, :-2], a[:, 1:-1])[1]),
    )
    offset = get_offset(offset)
    result = core.output(result, close.index, "partial_autocorrelation", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


partial_autocorrelation.__doc__ = """
Name:
    Partial Autocorrelation

Description:
    Lag-two partial correlation after regressing endpoints on the intervening price.

Sources:
    Discrete spectral analysis and finite-sample information measures.

Formula:
    result = windows(close, length, lambda a: corr(ols(a[:, 2:], a[:, 1:-1])[1], ols(a[:, :-2], a[:, 1:-1])[1]))

Availability:
    The first complete window ends at bar 32 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Signed linear dependence after controlling for lag one.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 4. Default is 32.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: partial_autocorrelation on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    partial_autocorrelation:
        Signed linear dependence after controlling for lag one.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.partial_autocorrelation(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.partial_autocorrelation(length=34, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("partial_autocorrelation", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Short windows can exhibit spurious structure. Compare with surrogate series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(partial_autocorrelation)


if __name__ == "__main__":
    test()
