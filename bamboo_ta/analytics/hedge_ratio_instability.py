"""Closed-bar hedge ratio instability."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def hedge_ratio_instability(
    close: pd.Series,
    benchmark: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Sample deviation of consecutive rolling price hedge slopes with intercept."""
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
    beta = core.windows(close, length, lambda x, y: core.ols(x, y)[0], benchmark)
    result = beta.rolling(length).std()
    offset = get_offset(offset)
    result = core.output(result, close.index, "hedge_ratio_instability", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


hedge_ratio_instability.__doc__ = """
Name:
    Hedge Ratio Instability

Description:
    Sample deviation of consecutive rolling price hedge slopes with intercept.

Sources:
    Two-price spreads and least-squares hedge statistics.

Formula:
    beta = windows(close, length, lambda x, y: ols(x, y)[0], benchmark)
    result = beta.rolling(length).std()

Availability:
    Requires 59 prices by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Large values suggest an unstable hedge.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - benchmark (pd.Series): Second aligned price series.
    - length (int): Trailing bars. Minimum 2. Default is 30.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: hedge_ratio_instability on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    hedge_ratio_instability:
        Large values suggest an unstable hedge.

Examples:
    import bamboo_ta as bta
    # Illustration only. Substitute the second asset's aligned closes.
    benchmark = df['open']

    # Method 1: Direct call
    value = bta.hedge_ratio_instability(df['close'], benchmark)

    # Method 2: Customize the frame calculation
    alternate = df.bta.hedge_ratio_instability(benchmark=benchmark, length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hedge_ratio_instability", benchmark=benchmark, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Estimate levels only on synchronized, consistently adjusted series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(hedge_ratio_instability)


if __name__ == "__main__":
    test()
