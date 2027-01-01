"""Closed-bar spread divergence events."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def spread_divergence_events(
    close: pd.Series,
    benchmark: pd.Series,
    length: int = 30,
    limit: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """First crossing of a positive or negative log spread z-score threshold, based on sample deviation."""
    length = core.count(length, 2)
    core.number(limit, "limit", False)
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
    result = core.flags((z >= limit) & (z.shift() < limit), z + z.shift()) - core.flags(
        (z <= -limit) & (z.shift() > -limit), z + z.shift()
    )
    offset = get_offset(offset)
    result = core.output(result, close.index, "spread_divergence_events", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


spread_divergence_events.__doc__ = """
Name:
    Spread Divergence Events

Description:
    First crossing of a positive or negative log spread z-score threshold, based on sample
    deviation.

Sources:
    Two-price spreads and least-squares hedge statistics.

Formula:
    z = distance(log(close) - log(benchmark), length)
    result = flags((z >= limit) & (z.shift() < limit), z + z.shift()) - flags((z <= -limit) & (z.shift() > -limit), z + z.shift())

Availability:
    Requires 31 valid pairs by default with nonzero dispersion. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    One above the upper barrier, minus one below the lower barrier and zero otherwise.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - benchmark (pd.Series): Second aligned price series.
    - length (int): Trailing bars. Minimum 2. Default is 30.
    - limit (float): Positive standard deviation threshold. Default is 2.0.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: spread_divergence_events on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    spread_divergence_events:
        One above the upper barrier, minus one below the lower barrier and zero otherwise.

Examples:
    import bamboo_ta as bta
    # Illustration only. Substitute the second asset's aligned closes.
    benchmark = df['open']

    # Method 1: Direct call
    value = bta.spread_divergence_events(df['close'], benchmark)

    # Method 2: Customize the frame calculation
    alternate = df.bta.spread_divergence_events(benchmark=benchmark, length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("spread_divergence_events", benchmark=benchmark, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Estimate levels only on synchronized, consistently adjusted series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(spread_divergence_events)


if __name__ == "__main__":
    test()
