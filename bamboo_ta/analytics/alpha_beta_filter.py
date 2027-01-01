"""Closed-bar alpha beta filter."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def alpha_beta_filter(
    close: pd.Series,
    alpha: float = 0.3,
    beta: float = 0.1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Correct the projected local level and velocity using the one-step error. Velocity receives beta times the error."""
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
        return level + speed + alpha * error, speed + beta * error

    result = core.recurrence(close, update, lambda v: (v, 0.0))
    offset = get_offset(offset)
    result = core.output(result, close.index, "alpha_beta_filter", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


alpha_beta_filter.__doc__ = """
Name:
    Alpha Beta Filter

Description:
    Correct the projected local level and velocity using the one-step error. Velocity receives
    beta times the error.

Sources:
    Discrete-time causal filtering and state-space recursions.

Formula:
    def update(state, value):
        level, speed = state
        error = value - level - speed
        return (level + speed + alpha * error, speed + beta * error)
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
    pd.Series: alpha_beta_filter on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    alpha_beta_filter:
        Filtered level at the close.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.alpha_beta_filter(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.alpha_beta_filter(alpha=0.27, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("alpha_beta_filter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Initialization matters. Preserve identical input history for replay.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(alpha_beta_filter)


if __name__ == "__main__":
    test()
