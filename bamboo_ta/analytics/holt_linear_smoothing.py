"""Closed-bar holt linear smoothing."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def holt_linear_smoothing(
    close: pd.Series,
    alpha: float = 0.3,
    beta: float = 0.1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Correct the projected local level and velocity using the one-step error. Holt trend receives beta times the level correction."""
    core.number(alpha, "alpha", True)
    core.number(beta, "beta", True)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)

    def update(state, value):
        level, speed = state
        error = value - level - speed
        return level + speed + alpha * error, speed + beta * alpha * error

    result = core.recurrence(close, update, lambda v: (v, 0.0))
    offset = get_offset(offset)
    result = core.output(result, close.index, "holt_linear_smoothing", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


holt_linear_smoothing.__doc__ = """
Name:
    Holt Linear Smoothing

Description:
    Correct the projected local level and velocity using the one-step error. Holt trend
    receives beta times the level correction.

Sources:
    Discrete-time causal filtering and state-space recursions.

Formula:
    def update(state, value):
        level, speed = state
        error = value - level - speed
        return (level + speed + alpha * error, speed + beta * alpha * error)
    result = recurrence(close, update, lambda v: (v, 0.0))

Availability:
    Seeded at the first price with zero slope. Gaps restart the state. Read at the current
    close. Undefined ratios remain missing before optional filling.

Interpretation:
    Filtered level at the close.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - alpha (float): Level gain between zero and one. Default is 0.3.
    - beta (float): Trend gain between zero and one. Default is 0.1.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: holt_linear_smoothing on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    holt_linear_smoothing:
        Filtered level at the close.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.holt_linear_smoothing(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.holt_linear_smoothing(alpha=0.27, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("holt_linear_smoothing", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Initialization matters. Preserve identical input history for replay.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(holt_linear_smoothing)


if __name__ == "__main__":
    test()
