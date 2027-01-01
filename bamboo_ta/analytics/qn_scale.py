"""Closed-bar qn scale."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def qn_scale(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Multiply the h choose 2 order statistic of pair distances by 2.219144466, with h = floor(n/2)+1."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, core.qn)
    offset = get_offset(offset)
    result = core.output(result, close.index, "qn_scale", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


qn_scale.__doc__ = """
Name:
    Qn Scale

Description:
    Multiply the h choose 2 order statistic of pair distances by 2.219144466, with h =
    floor(n/2)+1.

Sources:
    Rousseeuw and Croux Qn asymptotic scale estimator.

Formula:
    result = windows(close, length, qn)

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Gaussian-consistent robust scale without a finite-sample multiplier.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: qn_scale on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    qn_scale:
        Gaussian-consistent robust scale without a finite-sample multiplier.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.qn_scale(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.qn_scale(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("qn_scale", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Window statistics weight observations equally unless specified.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(qn_scale)


if __name__ == "__main__":
    test()
