"""Closed-bar up down capture momentum."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def up_down_capture_momentum(
    close: pd.Series,
    benchmark: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Subtract downside from upside arithmetic return capture using sums conditional on benchmark sign."""
    length = core.count(length, 4)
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
    r = core.ret(close)
    result = core.windows(
        r,
        length,
        lambda a, b: (
            (a * (b > 0)).sum(axis=1) / np.maximum(b, 0).sum(axis=1)
            - (a * (b < 0)).sum(axis=1) / np.minimum(b, 0).sum(axis=1)
        ),
        core.ret(benchmark),
    )
    offset = get_offset(offset)
    result = core.output(result, close.index, "up_down_capture_momentum", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


up_down_capture_momentum.__doc__ = """
Name:
    Up Down Capture Momentum

Description:
    Subtract downside from upside arithmetic return capture using sums conditional on
    benchmark sign.

Sources:
    Bamboo TA price-path and benchmark-relative momentum definitions.

Formula:
    r = ret(close)
    result = windows(r, length, lambda a, b: (a * (b > 0)).sum(axis=1) / np.maximum(b, 0).sum(axis=1) - (a * (b < 0)).sum(axis=1) / np.minimum(b, 0).sum(axis=1), ret(benchmark))

Availability:
    Requires 21 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Positive when participation is greater during benchmark rises.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - benchmark (pd.Series): Second aligned price series.
    - length (int): Trailing bars. Minimum 4. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: up_down_capture_momentum on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    up_down_capture_momentum:
        Positive when participation is greater during benchmark rises.

Examples:
    import bamboo_ta as bta
    # Illustration only. Substitute the second asset's aligned closes.
    benchmark = df['open']

    # Method 1: Direct call
    value = bta.up_down_capture_momentum(df['close'], benchmark)

    # Method 2: Customize the frame calculation
    alternate = df.bta.up_down_capture_momentum(benchmark=benchmark, length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("up_down_capture_momentum", benchmark=benchmark, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use matching timestamps and units when comparing momentum across markets.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(up_down_capture_momentum)


if __name__ == "__main__":
    test()
