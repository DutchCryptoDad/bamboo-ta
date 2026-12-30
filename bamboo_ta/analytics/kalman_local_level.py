"""Closed-bar kalman local level."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def kalman_local_level(
    close: pd.Series,
    process_noise: float = 0.01,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Kalman estimate with unit measurement noise, identity initial covariance, scaled identity process covariance and constant level."""
    core.number(process_noise, "process_noise", False)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.kalman(close, process_noise, trend=False)
    offset = get_offset(offset)
    result = core.output(result, close.index, "kalman_local_level", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


kalman_local_level.__doc__ = """
Name:
    Kalman Local Level

Description:
    Kalman estimate with unit measurement noise, identity initial covariance, scaled identity
    process covariance and constant level.

Sources:
    Discrete-time causal filtering and state-space recursions.

Formula:
    Set m to first price and P to one. Predict V = P + process_noise. Set gain K = V/(1+V),
    then m = m + K(price-m), P = (1-K)V. Return m.

Availability:
    Starts with first finite price and restarts after gaps. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Filtered price level.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - process_noise (float): Positive process to measurement variance ratio. Default is 0.01.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: kalman_local_level on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    kalman_local_level:
        Filtered price level.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.kalman_local_level(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.kalman_local_level(process_noise=0.009, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("kalman_local_level", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Initialization matters. Preserve identical input history for replay.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(kalman_local_level)


if __name__ == "__main__":
    test()
