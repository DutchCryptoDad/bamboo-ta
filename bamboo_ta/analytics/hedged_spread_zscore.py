"""Closed-bar hedged spread zscore."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def hedged_spread_zscore(
    close: pd.Series,
    benchmark: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Last residual divided by sample residual deviation in a trailing regression of asset on benchmark price with intercept."""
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

    def normalized(x, y):
        residual = core.ols(x, y)[1]
        return residual[:, -1] / residual.std(axis=1, ddof=1)

    result = core.windows(close, length, normalized, benchmark)
    offset = get_offset(offset)
    result = core.output(result, close.index, "hedged_spread_zscore", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


hedged_spread_zscore.__doc__ = """
Name:
    Hedged Spread Zscore

Description:
    Last residual divided by sample residual deviation in a trailing regression of asset on
    benchmark price with intercept.

Sources:
    Two-price spreads and least-squares hedge statistics.

Formula:
    def normalized(x, y):
        residual = ols(x, y)[1]
        return residual[:, -1] / residual.std(axis=1, ddof=1)
    result = windows(close, length, normalized, benchmark)

Availability:
    The first complete window ends at bar 30 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Positive means the asset is above its fitted level.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - benchmark (pd.Series): Second aligned price series.
    - length (int): Trailing bars. Minimum 2. Default is 30.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: hedged_spread_zscore on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    hedged_spread_zscore:
        Positive means the asset is above its fitted level.

Examples:
    import bamboo_ta as bta
    # Illustration only. Substitute the second asset's aligned closes.
    benchmark = df['open']

    # Method 1: Direct call
    value = bta.hedged_spread_zscore(df['close'], benchmark)

    # Method 2: Customize the frame calculation
    alternate = df.bta.hedged_spread_zscore(benchmark=benchmark, length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hedged_spread_zscore", benchmark=benchmark, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Estimate levels only on synchronized, consistently adjusted series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(hedged_spread_zscore)


if __name__ == "__main__":
    test()
