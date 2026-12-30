"""Closed-bar one euro filter."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def one_euro_filter(
    close: pd.Series,
    beta: float = 0.01,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """One Euro variant with unit sample interval, half-weight derivative smoothing and cutoff 0.05 + beta times absolute smoothed derivative."""
    core.number(beta, "beta", True)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.euro(close, beta)
    offset = get_offset(offset)
    result = core.output(result, close.index, "one_euro_filter", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


one_euro_filter.__doc__ = """
Name:
    One Euro Filter

Description:
    One Euro variant with unit sample interval, half-weight derivative smoothing and cutoff
    0.05 + beta times absolute smoothed derivative.

Sources:
    Casiez, Roussel and Vogel One Euro filter, using a fixed derivative gain.

Formula:
    Smooth price differences with gain 0.5. Let cutoff = 0.05 + beta abs(smoothed difference),
    a = 2 pi cutoff / (1 + 2 pi cutoff). Update level by a times the price innovation.

Availability:
    Starts at the first price and restarts after gaps. Read at the current close. Undefined
    ratios remain missing before optional filling.

Interpretation:
    Faster changes raise the cutoff and reduce smoothing.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - beta (float): Positive sensitivity to speed. Default is 0.01.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: one_euro_filter on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    one_euro_filter:
        Faster changes raise the cutoff and reduce smoothing.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.one_euro_filter(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.one_euro_filter(beta=0.009, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("one_euro_filter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Initialization matters. Preserve identical input history for replay.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(one_euro_filter)


if __name__ == "__main__":
    test()
