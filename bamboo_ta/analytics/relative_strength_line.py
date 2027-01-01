"""Closed-bar relative strength line."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def relative_strength_line(
    close: pd.Series,
    benchmark: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Price ratio rebased to 100 at the start of the chosen horizon."""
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
    price = core.ratio(close, benchmark)
    result = 100 * core.ratio(price, price.shift(length))
    offset = get_offset(offset)
    result = core.output(result, close.index, "relative_strength_line", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


relative_strength_line.__doc__ = """
Name:
    Relative Strength Line

Description:
    Price ratio rebased to 100 at the start of the chosen horizon.

Sources:
    Two-price spreads and least-squares hedge statistics.

Formula:
    price = ratio(close, benchmark)
    result = 100 * ratio(price, price.shift(length))

Availability:
    Requires 31 prices by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Above 100 indicates relative outperformance.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - benchmark (pd.Series): Second aligned price series.
    - length (int): Trailing bars. Minimum 2. Default is 30.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: relative_strength_line on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    relative_strength_line:
        Above 100 indicates relative outperformance.

Examples:
    import bamboo_ta as bta
    # Illustration only. Substitute the second asset's aligned closes.
    benchmark = df['open']

    # Method 1: Direct call
    value = bta.relative_strength_line(df['close'], benchmark)

    # Method 2: Customize the frame calculation
    alternate = df.bta.relative_strength_line(benchmark=benchmark, length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("relative_strength_line", benchmark=benchmark, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Estimate levels only on synchronized, consistently adjusted series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(relative_strength_line)


if __name__ == "__main__":
    test()
