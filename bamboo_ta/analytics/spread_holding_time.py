"""Closed-bar spread holding time."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def spread_holding_time(
    close: pd.Series,
    benchmark: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Count current consecutive bars on one side of the rolling mean log spread."""
    length = core.count(length, 2)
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
    z = core.distance(core.log(close) - core.log(benchmark), length)
    result = core.duration(np.sign(z))
    offset = get_offset(offset)
    result = core.output(result, close.index, "spread_holding_time", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


spread_holding_time.__doc__ = """
Name:
    Spread Holding Time

Description:
    Count current consecutive bars on one side of the rolling mean log spread.

Sources:
    Two-price spreads and least-squares hedge statistics.

Formula:
    z = distance(log(close) - log(benchmark), length)
    result = duration(np.sign(z))

Availability:
    Requires 30 valid pairs by default with nonzero dispersion. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Inclusive duration in bars, with exact ties forming a state.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - benchmark (pd.Series): Second aligned price series.
    - length (int): Trailing bars. Minimum 2. Default is 30.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: spread_holding_time on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    spread_holding_time:
        Inclusive duration in bars, with exact ties forming a state.

Examples:
    import bamboo_ta as bta
    # Illustration only. Substitute the second asset's aligned closes.
    benchmark = df['open']

    # Method 1: Direct call
    value = bta.spread_holding_time(df['close'], benchmark)

    # Method 2: Customize the frame calculation
    alternate = df.bta.spread_holding_time(benchmark=benchmark, length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("spread_holding_time", benchmark=benchmark, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Estimate levels only on synchronized, consistently adjusted series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(spread_holding_time)


if __name__ == "__main__":
    test()
