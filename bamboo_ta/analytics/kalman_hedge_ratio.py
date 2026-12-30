"""Closed-bar kalman hedge ratio."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def kalman_hedge_ratio(
    close: pd.Series,
    benchmark: pd.Series,
    process_noise: float = 0.001,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Random-walk slope in close = beta times benchmark plus unit-variance noise. Update predicted variance P by adding process noise, then apply gain P times benchmark divided by 1 + P times benchmark squared."""
    core.number(process_noise, "process_noise", False)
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
    result = core.hedge_kalman(close, benchmark, process_noise)
    offset = get_offset(offset)
    result = core.output(result, close.index, "kalman_hedge_ratio", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


kalman_hedge_ratio.__doc__ = """
Name:
    Kalman Hedge Ratio

Description:
    Random-walk slope in close = beta times benchmark plus unit-variance noise. Update
    predicted variance P by adding process noise, then apply gain P times benchmark divided by
    1 + P times benchmark squared.

Sources:
    Two-price spreads and least-squares hedge statistics.

Formula:
    result = hedge_kalman(close, benchmark, process_noise)

Availability:
    Starts with zero slope and unit variance before the first pair and restarts after gaps.
    Read at the current close. Undefined ratios remain missing before optional filling.

Interpretation:
    Filtered hedge coefficient without intercept.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - benchmark (pd.Series): Second aligned price series.
    - process_noise (float): Positive prior variance increment per row. Default is 0.001.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: kalman_hedge_ratio on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    kalman_hedge_ratio:
        Filtered hedge coefficient without intercept.

Examples:
    import bamboo_ta as bta
    # Illustration only. Substitute the second asset's aligned closes.
    benchmark = df['open']

    # Method 1: Direct call
    value = bta.kalman_hedge_ratio(df['close'], benchmark)

    # Method 2: Customize the frame calculation
    alternate = df.bta.kalman_hedge_ratio(benchmark=benchmark, process_noise=0.0009, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("kalman_hedge_ratio", benchmark=benchmark, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Estimate levels only on synchronized, consistently adjusted series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(kalman_hedge_ratio)


if __name__ == "__main__":
    test()
