"""Closed-bar rolling hedge ratio."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def rolling_hedge_ratio(
    close: pd.Series,
    benchmark: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Regress asset price on benchmark price including an intercept."""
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
    result = core.windows(close, length, lambda x, y: core.ols(x, y)[0], benchmark)
    offset = get_offset(offset)
    result = core.output(result, close.index, "rolling_hedge_ratio", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


rolling_hedge_ratio.__doc__ = """
Name:
    Rolling Hedge Ratio

Description:
    Regress asset price on benchmark price including an intercept.

Sources:
    Two-price spreads and least-squares hedge statistics.

Formula:
    result = windows(close, length, lambda x, y: ols(x, y)[0], benchmark)

Availability:
    The first complete window ends at bar 30 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Hedge size in benchmark units per asset unit.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - benchmark (pd.Series): Second aligned price series.
    - length (int): Trailing bars. Minimum 2. Default is 30.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: rolling_hedge_ratio on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    rolling_hedge_ratio:
        Hedge size in benchmark units per asset unit.

Examples:
    import bamboo_ta as bta
    # Illustration only. Substitute the second asset's aligned closes.
    benchmark = df['open']

    # Method 1: Direct call
    value = bta.rolling_hedge_ratio(df['close'], benchmark)

    # Method 2: Customize the frame calculation
    alternate = df.bta.rolling_hedge_ratio(benchmark=benchmark, length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rolling_hedge_ratio", benchmark=benchmark, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Estimate levels only on synchronized, consistently adjusted series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rolling_hedge_ratio)


if __name__ == "__main__":
    test()
